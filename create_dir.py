import os

# Define the directory structure
structure = {
    "network_intrusion_detection": {
        "models": ["cnn_model.h5", "lstm_model.h5", "scaler.pkl", "lstm_scaler.pkl"],
        "templates": [
            "base.html", "index.html", "login.html", "register.html",
            "dashboard.html", "predict.html", "result.html"
        ],
        "static": ["style.css"],
        "files": ["app.py", "database.db"]
    }
}

# Function to create directories and files
def create_structure(base_path, structure):
    for folder, content in structure.items():
        root = os.path.join(base_path, folder)
        os.makedirs(root, exist_ok=True)

        # Create subfolders and files
        for key, values in content.items():
            if key == "files":
                for file in values:
                    open(os.path.join(root, file), "a").close()
            else:
                subfolder = os.path.join(root, key)
                os.makedirs(subfolder, exist_ok=True)
                for file in values:
                    open(os.path.join(subfolder, file), "a").close()

# Run the function
create_structure(".", structure)

print("✅ Project structure created successfully!")
