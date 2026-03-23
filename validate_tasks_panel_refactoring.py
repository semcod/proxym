#!/usr/bin/env python3
"""Validation script for TasksPanel refactoring."""

import sys
import os

# Add parent directory to path to import utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.validation_common import (
    validate_jsx_component,
    count_complexity,
    print_validation_header,
    print_complexity_analysis,
    print_summary_footer,
    run_validation,
)


def main():
    """Validate TasksPanel refactoring."""
    components = {
        'TasksViewControls.jsx': ['TasksViewControls'],
        'TasksBoard.jsx': ['TasksBoard'],
        'TasksList.jsx': ['TasksList'],
        'TasksTable.jsx': ['TasksTable'],
        'TasksRecentJobs.jsx': ['TasksRecentJobs'],
        'TasksPanelRefactored.jsx': ['TasksPanelRefactored']
    }
    
    base_path = 'src/proxym/dashboard/components/tasks'
    original_file = 'src/proxym/dashboard/components/tasks.jsx'
    
    benefits_text = """  ✅ Separated task management into focused components
  ✅ Improved reusability of task logic
  ✅ Enhanced testability with isolated components
  ✅ Better maintainability through modular design"""
    
    return run_validation(
        title="TasksPanel Refactoring",
        components=components,
        base_path=base_path,
        original_file=original_file,
        benefits_text=benefits_text
    )

if __name__ == "__main__":
    main()
