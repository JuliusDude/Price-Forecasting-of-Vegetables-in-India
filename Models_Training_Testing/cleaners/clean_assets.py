import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import os
from pathlib import Path

# Working directory
WORKSPACE = Path(r"f:\Project\TNAU")

# Model-related extensions to delete outside of raw datasets
MODEL_EXTENSIONS = {".pkl", ".h5", ".keras"}

def clean_project():
    print("Scanning project workspace for outputs and model files...")
    
    deleted_files = []
    failed_files = []
    
    # We will traverse f:\Project\TNAU\AI-MAKE
    ai_make_dir = WORKSPACE / "AI-MAKE"
    if not ai_make_dir.exists():
        print(f"Error: {ai_make_dir} does not exist.")
        return
        
    for root, dirs, files in os.walk(ai_make_dir):
        root_path = Path(root)
        
        # 1. Check if the current directory is an "output" folder
        is_output_dir = root_path.name.lower() == "output"
        
        for file in files:
            file_path = root_path / file
            
            # Deletion criteria:
            # A) Inside an "output" directory (delete all contents)
            # B) Has a model extension (.pkl, .h5, .keras) anywhere inside the AI-MAKE directory
            should_delete = False
            reason = ""
            
            if is_output_dir:
                should_delete = True
                reason = "Inside output folder"
            elif file_path.suffix.lower() in MODEL_EXTENSIONS:
                should_delete = True
                reason = f"Model binary file ({file_path.suffix})"
                
            if should_delete:
                try:
                    # Double check we are not deleting any source python scripts or raw input data
                    if file_path.suffix.lower() in {".py", ".ipynb"}:
                        print(f"[!] Skipped python/notebook file to prevent code loss: {file_path}")
                        continue
                    if "data" in file_path.parts and file_path.suffix.lower() == ".csv" and not is_output_dir:
                        # Raw datasets are typically inside a 'data' folder
                        print(f"[!] Skipped raw dataset file to prevent data loss: {file_path}")
                        continue
                        
                    os.remove(file_path)
                    print(f"[+] Deleted ({reason}): {file_path.relative_to(WORKSPACE)}")
                    deleted_files.append(file_path)
                except Exception as e:
                    print(f"[-] Failed to delete {file_path}: {e}")
                    failed_files.append((file_path, e))

    print("\n" + "="*50)
    print(f"Cleanup Completed successfully!")
    print(f"Total files deleted: {len(deleted_files)}")
    if failed_files:
        print(f"Failed deletions: {len(failed_files)}")
    print("="*50)

if __name__ == "__main__":
    clean_project()
