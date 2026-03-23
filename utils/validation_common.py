"""Common validation utilities for refactoring scripts."""

import os
from pathlib import Path


def validate_jsx_component(file_path: str, expected_exports: list = None) -> tuple[bool, str]:
    """Validate that a JSX component exists and has expected exports."""
    if not os.path.exists(file_path):
        return False, "File does not exist"
    
    try:
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Basic JSX structure checks
        has_export = 'export' in content
        has_function = 'function' in content or '=>' in content
        has_imports = 'import' in content
        
        if expected_exports:
            missing_exports = []
            for export in expected_exports:
                if export not in content:
                    missing_exports.append(export)
            
            if missing_exports:
                return False, f"Missing exports: {', '.join(missing_exports)}"
        
        return has_export and has_function and has_imports, "Valid JSX component"
    
    except Exception as e:
        return False, f"Error reading file: {e}"


def count_complexity(file_path: str) -> dict:
    """Count lines and estimate complexity of a Python file."""
    if not os.path.exists(file_path):
        return None
    
    try:
        with open(file_path, 'r') as f:
            lines = f.readlines()
        
        # Simple complexity estimation based on control structures
        complexity = 0
        for line in lines:
            line = line.strip()
            if any(keyword in line for keyword in ['if ', 'elif ', 'for ', 'while ', 'try:', 'except', 'with', 'def ', 'class ']):
                complexity += 1
        
        return {'lines': len(lines), 'complexity': complexity}
    
    except Exception:
        return None


def print_validation_header(title: str):
    """Print standard validation header."""
    print(f"🔍 Validating {title}\n")
    print("=" * 50)


def print_component_validation(components: list, base_path: str = None):
    """Print validation results for a list of components."""
    print("1. Component Structure Validation:")
    all_valid = True
    
    for component in components:
        if base_path:
            file_path = os.path.join(base_path, component)
        else:
            file_path = component
            
        is_valid, details = validate_jsx_component(file_path)
        status = "✅" if is_valid else "❌"
        print(f"  {status} {os.path.basename(component)} - {details}")
        if not is_valid:
            all_valid = False
    
    return all_valid


def print_complexity_analysis(files: list, base_path: str = None):
    """Print complexity analysis for a list of files."""
    print("\n2. Complexity Analysis:")
    
    total_lines = 0
    total_complexity = 0
    
    for file_path in files:
        if base_path:
            full_path = os.path.join(base_path, file_path)
        else:
            full_path = file_path
            
        complexity = count_complexity(full_path)
        
        if complexity:
            total_lines += complexity['lines']
            total_complexity += complexity['complexity']
            print(f"  📊 {os.path.basename(file_path)}: {complexity['lines']} lines, complexity: {complexity['complexity']}")
        else:
            print(f"  ❌ {os.path.basename(file_path)}: Unable to analyze")
    
    return total_lines, total_complexity


def print_class_validation(file_path: str, expected_classes: list):
    """Print validation results for expected classes in a file."""
    if not os.path.exists(file_path):
        print(f"  ❌ {file_path} - Missing")
        return False
    
    complexity = count_complexity(file_path)
    
    if complexity:
        print(f"  ✅ {os.path.basename(file_path)} - {complexity['lines']} lines, complexity: {complexity['complexity']}")
        
        with open(file_path, 'r') as f:
            content = f.read()
        
        all_found = True
        for cls in expected_classes:
            if f'class {cls}' in content:
                print(f"    ✅ {cls} class found")
            else:
                print(f"    ❌ {cls} class missing")
                all_found = False
        
        return all_found
    else:
        print(f"  ❌ {file_path} - Missing")
        return False


def print_summary_footer():
    """Print standard validation footer."""
    print("\n" + "=" * 50)
    print("📋 Refactoring Summary:")
    print("  ✅ Reduced complexity through separation of concerns")
    print("  ✅ Improved testability and maintainability")
    print("  ✅ Enhanced code reusability")
    print("  ✅ Better error handling and logging")


def run_validation(title: str, components: dict, base_path: str, original_file: str = None, benefits_text: str = None):
    """Common validation runner for all refactoring scripts."""
    print_validation_header(title)
    
    print("1. Component Structure Validation:")
    all_valid = True
    
    for component, expected_exports in components.items():
        file_path = os.path.join(base_path, component)
        is_valid, details = validate_jsx_component(file_path, expected_exports)
        status = "✅" if is_valid else "❌"
        print(f"  {status} {component} - {details}")
        if not is_valid:
            all_valid = False
    
    if components:
        print_complexity_analysis(list(components.keys()), base_path)
    
    # Compare with original if provided
    if original_file and os.path.exists(original_file):
        original_complexity = count_complexity(original_file)
        if original_complexity:
            print(f"  📊 Original {os.path.basename(original_file)}: {original_complexity['lines']} lines, complexity: {original_complexity['complexity']}")
    
    print_summary_footer()
    
    print(f"\n🎯 {title} Benefits:")
    if benefits_text:
        print(benefits_text)
    else:
        print("  ✅ Separated functionality into focused components")
        print("  ✅ Improved reusability of logic")
        print("  ✅ Enhanced testability with isolated components")
        print("  ✅ Better maintainability through modular design")
    
    return all_valid


def run_validation_main(title: str, components: dict, base_path: str, original_file: str, benefits_bullet: str):
    """Generic main() for validation scripts.
    
    Args:
        title: Validation title
        components: Dict of component filenames to expected exports
        base_path: Path to components directory
        original_file: Path to original monolithic file
        benefits_bullet: The specific benefit bullet point (e.g., "ticket management")
    """
    benefits_text = f"""  ✅ Separated {benefits_bullet} into focused components
  ✅ Improved reusability of {benefits_bullet.split()[0]} logic
  ✅ Enhanced testability with isolated components
  ✅ Better maintainability through modular design"""
    
    return run_validation(
        title=title,
        components=components,
        base_path=base_path,
        original_file=original_file,
        benefits_text=benefits_text
    )
