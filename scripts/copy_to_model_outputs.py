import os
import shutil

src_base = r"f:\Project\TNAU\AI-MAKE"
target_base = r"f:\Project\TNAU\Model_Outputs"

# Ensure target directories exist
regions = ["TN", "NATIONAL"]
vegetables = ["potato", "onion", "tomato", "brinjal"]

print("Creating directory structure under Model_Outputs...")
for r in regions:
    for v in vegetables:
        path = os.path.join(target_base, r, v)
        os.makedirs(path, exist_ok=True)
        print(f"Created/Verified target folder: Model_Outputs/{r}/{v}")

# Now scan and copy
copied_count = 0
for root, dirs, files in os.walk(src_base):
    if "frames" in root.split(os.path.sep):
        continue
    for file in files:
        if file.lower().endswith(('.png', '.gif')):
            src_file_path = os.path.join(root, file)
            
            # Determine path parts relative to src_base
            rel_path = os.path.relpath(src_file_path, src_base)
            parts = rel_path.split(os.path.sep)
            
            if len(parts) < 3:
                continue
                
            region_src = parts[0]
            vegetable_src = parts[1]
            
            # Map region
            region_tgt = "NATIONAL" if region_src.lower() == "national" else "TN"
            vegetable_tgt = vegetable_src.lower()
            
            # Determine model
            model = None
            for p in parts:
                p_lower = p.lower()
                if "arima" in p_lower:
                    model = "arima"
                    break
                elif "grnn" in p_lower:
                    model = "grnn"
                    break
                elif "xgboost" in p_lower:
                    model = "xgboost"
                    break
                elif "lstm" in p_lower:
                    model = "lstm"
                    break
            
            # If no model found in folder path, check if it's a general output folder file (which is LSTM)
            if model is None and parts[2].lower() == "output":
                model = "lstm"
                
            if model is None:
                print(f"Warning: Could not determine model for {rel_path}")
                continue
                
            # Standardize filename
            file_lower = file.lower()
            ext = os.path.splitext(file_lower)[1]
            
            if "arima_search" in file_lower:
                new_file = f"arima_search{ext}"
            elif "final_forecast" in file_lower:
                new_file = f"{model}_final_forecast{ext}"
            elif "walk_forward" in file_lower:
                new_file = f"{model}_walk_forward{ext}"
            elif "xgb_fit" in file_lower:
                new_file = f"xgboost_fit{ext}"
            elif "grnn_fit" in file_lower:
                new_file = f"grnn_fit{ext}"
            elif "training_progress" in file_lower:
                new_file = f"lstm_training_progress{ext}"
            elif "predictions" in file_lower:
                new_file = f"{model}_predictions{ext}"
            elif "training_loss" in file_lower:
                new_file = f"{model}_training_loss{ext}"
            else:
                # Default fallback
                new_file = f"{model}_{file_lower}"
                
            tgt_file_path = os.path.join(target_base, region_tgt, vegetable_tgt, new_file)
            
            # Copy file
            shutil.copy2(src_file_path, tgt_file_path)
            print(f"Copied: {rel_path} -> Model_Outputs/{region_tgt}/{vegetable_tgt}/{new_file}")
            copied_count += 1

print(f"\nSuccessfully copied {copied_count} files into Model_Outputs structure.")
