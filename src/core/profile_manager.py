import json
import os

class ProfileManager:
    """Manages saving, loading, and exporting configuration profiles in JSON format."""

    @staticmethod
    def save_profile(filepath: str, data: dict) -> bool:
        """Saves configuration data dictionary to a JSON file."""
        try:
            # Ensure the directory exists (skip if filepath has no parent dir)
            parent_dir = os.path.dirname(filepath)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"[ProfileManager] Erro ao salvar perfil: {e}")
            return False

    @staticmethod
    def load_profile(filepath: str) -> dict | None:
        """Loads configuration data dictionary from a JSON file."""
        if not os.path.exists(filepath):
            return None
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Simple validation check of the main structure
            if not isinstance(data, dict):
                return None
            return data
        except Exception as e:
            print(f"[ProfileManager] Erro ao ler perfil: {e}")
            return None
