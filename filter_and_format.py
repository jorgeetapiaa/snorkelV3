#!/usr/bin/env python3
"""
Script to filter and format the difficulty_check.txt file.
Extracts the "View summary" agent logs section and organizes it by agent/task.
"""

import re
from pathlib import Path


def extract_section(lines: list[str], start_marker: str) -> list[str]:
    """Extract section starting from the marker."""
    start_idx = None
    for i, line in enumerate(lines):
        if start_marker in line:
            start_idx = i
            break
    
    if start_idx is None:
        return []
    
    return lines[start_idx:]


def parse_agent_task_from_header(header: str) -> tuple[str, str] | None:
    """Extract agent and task number from header like '==== Logs for jobs/github-action-claude-code-4-5-sonnet_tbench-task_1 ===='."""
    match = re.search(r'jobs/github-action-([^/]+)_tbench-task_(\d+)', header)
    if match:
        agent_key = match.group(1)
        task_num = match.group(2)
        
        # Normalize agent key
        if agent_key == 'claude-code-4-5-sonnet':
            agent = 'claude-code-4-5-sonnet'
        elif agent_key == 'codex-gpt5':
            agent = 'gpt5'
        else:
            return None
        
        return (agent, task_num)
    return None


def parse_file_path(line: str) -> str | None:
    """Extract file path from lines like '---- jobs/.../agent/claude-code.txt ----'."""
    match = re.search(r'----\s+(jobs/[^\s]+)\s+----', line)
    if match:
        return match.group(1)
    return None


def categorize_file_path(file_path: str) -> str:
    """Categorize file path as 'Logs' or 'Jobs'."""
    # Logs: verifier files (test output)
    if '/verifier/' in file_path:
        return 'Logs'
    # Jobs: agent files and exception files
    elif '/agent/' in file_path or 'exception.txt' in file_path:
        return 'Jobs'
    else:
        # Default to Jobs for other files
        return 'Jobs'


def organize_content(lines: list[str]) -> dict[str, dict[str, list[str]]]:
    """
    Organize content by agent-task, then by category (Logs/Jobs).
    
    Returns: {
        'claude-code-4-5-sonnet_tbench-task_1': {
            'Logs': [...],
            'Jobs': [...]
        },
        ...
    }
    """
    organized: dict[str, dict[str, list[str]]] = {}
    
    current_section: str | None = None
    current_category: str | None = None
    current_content: list[str] = []
    section_header: str | None = None  # Store the section header line
    
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Check for section header
        if line.startswith('==== Logs for jobs/'):
            # Save previous section if exists
            if current_section and current_category:
                if current_section not in organized:
                    organized[current_section] = {'Logs': [], 'Jobs': []}
                organized[current_section][current_category].extend(current_content)
            
            # Store the section header line
            section_header = line
            
            # Parse new section
            parsed = parse_agent_task_from_header(line)
            if parsed:
                agent, task_num = parsed
                if agent == 'claude-code-4-5-sonnet':
                    current_section = f'claude-code-4-5-sonnet_tbench-task_{task_num}'
                elif agent == 'gpt5':
                    current_section = f'gpt5_tbench-task_{task_num}'
                else:
                    current_section = None
                
                if current_section:
                    if current_section not in organized:
                        organized[current_section] = {'Logs': [], 'Jobs': []}
                    current_content = []
                    current_category = None
            i += 1
            continue
        
        # Check for file path marker
        file_path = parse_file_path(line)
        if file_path:
            # Save previous content
            if current_section and current_category:
                organized[current_section][current_category].extend(current_content)
            
            # Start new file section
            new_category = categorize_file_path(file_path)
            
            # If this is the first Logs content and we have a section header, prepend it
            if new_category == 'Logs' and section_header and current_section:
                # Check if Logs is empty (first time we're adding to Logs)
                if not organized[current_section]['Logs']:
                    current_content = [section_header, '']  # Add header and blank line
                else:
                    current_content = []
            else:
                # For Jobs or subsequent Logs files, start fresh
                current_content = []
            
            current_category = new_category
            current_content.append(line)  # Include the marker line
            i += 1
            continue
        
        # Regular content line
        if current_section and current_category:
            current_content.append(line)
        
        i += 1
    
    # Save last section
    if current_section and current_category:
        organized[current_section][current_category].extend(current_content)
    
    return organized


def escape_html(text: str) -> str:
    """Escape HTML special characters."""
    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;'))


def format_content_block(content: list[str]) -> str:
    """Format content lines into a code block."""
    if not content:
        return ''
    
    escaped_lines = [escape_html(line) for line in content]
    return '\n'.join(escaped_lines)


def format_output(organized: dict[str, dict[str, list[str]]], content_type: str) -> str:
    """
    Format organized content into markdown with collapsible sections.
    
    Args:
        organized: Dictionary of organized content by section and category
        content_type: Either 'Logs' or 'Jobs' to determine which content to include
    """
    output_lines: list[str] = []
    
    # Add header
    if content_type == 'Logs':
        output_lines.append('# Agent Logs')
    else:
        output_lines.append('# Agent Jobs')
    output_lines.append('')
    output_lines.append(f'This document contains agent {content_type.lower()} organized by agent and task.')
    output_lines.append('')
    
    # Define the order of sections
    section_order = [
        'claude-code-4-5-sonnet_tbench-task_1',
        'claude-code-4-5-sonnet_tbench-task_2',
        'claude-code-4-5-sonnet_tbench-task_3',
        'claude-code-4-5-sonnet_tbench-task_4',
        'claude-code-4-5-sonnet_tbench-task_5',
        'gpt5_tbench-task_1',
        'gpt5_tbench-task_2',
        'gpt5_tbench-task_3',
        'gpt5_tbench-task_4',
        'gpt5_tbench-task_5',
    ]
    
    for section_key in section_order:
        if section_key not in organized:
            # Create empty section if it doesn't exist
            organized[section_key] = {'Logs': [], 'Jobs': []}
        
        # Main section header (collapsible)
        content = format_content_block(organized[section_key].get(content_type, []))
        output_lines.append('<details>')
        output_lines.append(f'<summary><strong>{section_key}</strong></summary>')
        output_lines.append('')
        if content:
            output_lines.append('```')
            output_lines.append(content)
            output_lines.append('```')
        else:
            output_lines.append(f'*(No {content_type.lower()} found)*')
        output_lines.append('')
        output_lines.append('</details>')
        output_lines.append('')
    
    return '\n'.join(output_lines)


def main():
    input_file = Path('difficulty_check.txt')
    logs_output_file = Path('FORMATTED-Logs.md')
    jobs_output_file = Path('FORMATTED-Jobs.md')
    
    print(f"Reading {input_file}...")
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Remove trailing newlines for processing
    lines = [line.rstrip('\n') for line in lines]
    
    print("Extracting 'View summary' section...")
    section_lines = extract_section(lines, 'View summary:')
    
    if not section_lines:
        print("Error: Could not find 'View summary:' marker")
        return
    
    print("Organizing content by agent/task...")
    organized = organize_content(section_lines)
    
    print("Formatting Logs output...")
    logs_output = format_output(organized, 'Logs')
    
    print("Formatting Jobs output...")
    jobs_output = format_output(organized, 'Jobs')
    
    print(f"Writing to {logs_output_file}...")
    with open(logs_output_file, 'w', encoding='utf-8') as f:
        f.write(logs_output)
    
    print(f"Writing to {jobs_output_file}...")
    with open(jobs_output_file, 'w', encoding='utf-8') as f:
        f.write(jobs_output)
    
    print(f"Done! Output written to:")
    print(f"  - {logs_output_file}")
    print(f"  - {jobs_output_file}")
    print(f"Found {len(organized)} sections")


if __name__ == '__main__':
    main()
