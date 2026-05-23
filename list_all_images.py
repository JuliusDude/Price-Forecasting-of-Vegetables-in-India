import os

workspace_dir = r"f:\Project\TNAU\AI-MAKE"

print("Scanning for non-frame PNG and GIF files...")
all_files = []
for root, dirs, files in os.walk(workspace_dir):
    # Skip any path containing "frames"
    if "frames" in root.split(os.path.sep):
        continue
    for file in files:
        if file.lower().endswith(('.png', '.gif')):
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, workspace_dir)
            all_files.append((rel_path, full_path, os.path.getsize(full_path)))

print(f"\nFound {len(all_files)} non-frame image files:\n")
for idx, (rel, full, size) in enumerate(sorted(all_files), 1):
    print(f"{idx:3d}: {rel} ({size} bytes)")
