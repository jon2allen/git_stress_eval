#!/usr/bin/env python3
import argparse
import os
import subprocess
import sys
from typing import Dict, List, Optional

class RepoLogSnapshot:
    """Holds the unpruned code and structure representations across branches."""
    def __init__(self, repo_path: str):
        self.repo_path = os.path.abspath(repo_path)
        self.branches: List[str] = []
        self.current_branch: str = ""
        self.file_trees: Dict[str, List[str]] = {} # branch -> file list
        self.file_contents: Dict[str, Dict[str, str]] = {} # branch -> {filename -> content}
        self._capture_snapshot()

    def _run_git(self, args: List[str]) -> str:
        try:
            res = subprocess.run(
                ["git", "-C", self.repo_path] + args,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, check=True
            )
            return res.stdout.strip()
        except subprocess.CalledProcessError as e:
            return f"Git Error: {e.stderr.strip()}"

    def _capture_snapshot(self):
        if not os.path.exists(os.path.join(self.repo_path, ".git")):
            raise ValueError(f"Path '{self.repo_path}' is not a valid Git repository.")

        # 1. Capture branch tracking layout
        self.current_branch = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])
        branches_raw = self._run_git(["branch", "--format=%(refname:short)"])
        self.branches = [b for b in branches_raw.split("\n") if b]

        # 2. Extract files per branch using read-only trees to avoid checkouts
        for branch in self.branches:
            tree_raw = self._run_git(["ls-tree", "-r", branch, "--name-only"])
            files = [f for f in tree_raw.split("\n") if f]
            self.file_trees[branch] = files
            self.file_contents[branch] = {}

            # Populate content maps for text/source assets
            for file in files:
                if any(file.endswith(ext) for ext in ['.pas', '.md', '.txt', '.json', '.chatdsl', '.py', '.sh']):
                    content = self._run_git(["show", f"{branch}:{file}"])
                    self.file_contents[branch][file] = content


class LLMContextGenerator:
    """Controls context budgets, structural tree pruning, and output generation."""
    def __init__(self, snapshot: RepoLogSnapshot):
        self.snapshot = snapshot

    def prune_content(self, text: str, max_lines: int, ellipsis_placeholder: str = "[... Detailed Source Code Trimmed ...]") -> str:
        lines = text.splitlines()
        if len(lines) <= max_lines:
            return text
        
        half = max_lines // 2
        top_half = lines[:half]
        bottom_half = lines[-half:]
        return "\n".join(top_half) + f"\n\n{ellipsis_placeholder}\n\n" + "\n".join(bottom_half)

    def generate_payload(self, 
                         detail_level: str, 
                         target_branches: Optional[List[str]] = None,
                         max_source_lines: int = 100) -> str:
        branches_to_process = target_branches or self.snapshot.branches
        output = []

        output.append("=== REPOSITORY METADATA ===")
        output.append(f"Root Directory: {self.snapshot.repo_path}")
        output.append(f"Active Working Branch: {self.snapshot.current_branch}")
        output.append(f"Available Branches: {', '.join(self.snapshot.branches)}\n")

        for branch in branches_to_process:
            output.append(f"=== BRANCH VECTOR: {branch} ===")
            
            files = self.snapshot.file_trees.get(branch, [])
            output.append(f"Directory File Tree ({len(files)} items):")
            for f in files:
                output.append(f"  - {f}")
            output.append("")

            if detail_level == "low":
                output.append("Code Snippets: [Pruned completely due to Low-Detail profile rule]\n")
                continue

            output.append("--- Source Code Extraction Maps ---")
            contents = self.snapshot.file_contents.get(branch, {})
            
            if not contents:
                output.append("No trackable text/source files matched for this vector.\n")
                continue

            for filename, text in contents.items():
                output.append(f"File Target: {filename}")
                ext = filename.split('.')[-1] if '.' in filename else ''
                output.append(f"```{ext}")
                
                if detail_level == "medium":
                    # Aggressive pruning layer for quick contextual scans
                    processed_text = self.prune_content(text, max_lines=min(20, max_source_lines))
                else: 
                    # Complete expansion tracking up to individual constraints
                    processed_text = self.prune_content(text, max_lines=max_source_lines)
                    
                output.append(processed_text)
                output.append("```")
            output.append("\n")

        return "\n".join(output)


def main():
    parser = argparse.ArgumentParser(
        description="Extract and structure Git repository branch historical states into clean context payloads for LLM analysis."
    )
    parser.add_argument(
        "repo_dir", 
        nargs="?", 
        default=".", 
        help="Path to the directory housing the target Git repository (default: current working directory)."
    )
    parser.add_argument(
        "-d", "--detail", 
        choices=["low", "medium", "high"], 
        default="high",
        help="Detail retention profile: 'low' (trees only), 'medium' (truncated file previews), 'high' (full source maps). Default is high."
    )
    parser.add_argument(
        "-m", "--max-lines", 
        type=int, 
        default=500,
        help="Maximum source lines to extract per file before pruning occurs (default: 500)."
    )
    parser.add_argument(
        "-b", "--branches", 
        nargs="+", 
        help="Specific branch or space-separated branches to evaluate. If omitted, all branches are tracked."
    )
    parser.add_argument(
        "-o", "--output", 
        help="Path to a text file where output should be saved. If omitted, dumps directly to stdout."
    )

    args = parser.parse_args()

    if not os.path.isdir(args.repo_dir):
        print(f"Error: Target path '{args.repo_dir}' is not a valid directory.", file=sys.stderr)
        sys.exit(1)

    try:
        snapshot = RepoLogSnapshot(args.repo_dir)
        generator = LLMContextGenerator(snapshot)
        
        payload = generator.generate_payload(
            detail_level=args.detail,
            target_branches=args.branches,
            max_source_lines=args.max_lines
        )

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(payload)
            print(f"Success: Context payload cleanly compiled to '{args.output}'.")
        else:
            sys.stdout.write(payload + "\n")

    except ValueError as ve:
        print(f"Configuration Error: {ve}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Runtime Execution Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
