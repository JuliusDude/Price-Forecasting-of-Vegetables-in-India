import os

workspace_dir = r"f:\Project\TNAU\AI-MAKE"

print("Scanning for all PNG and GIF files in the workspace...")

all_files = []
for root, dirs, files in os.walk(workspace_dir):
    for file in files:
        if file.lower().endswith(('.png', '.gif')):
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, workspace_dir)
            all_files.append((rel_path, full_path, os.path.getsize(full_path)))

print(f"Found {len(all_files)} total image files.")

# Print the first 100 files to see their paths
for idx, (rel, full, size) in enumerate(all_files[:150], 1):
    print(f"{idx:3d}: {rel} ({size} bytes)")
