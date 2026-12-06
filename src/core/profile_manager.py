import json
import os
import re
import shutil


class ProfileManager:
    """Manages saving, loading, listing, duplicating, renaming, and deleting JSON profiles."""

    @staticmethod
    def sanitize_name(name: str) -> str:
        """Sanitizes a profile name into a safe Windows filename stem."""
        cleaned = re.sub(r'[<>:"/\\|?*]+', '', (name or '').strip())
        cleaned = re.sub(r'\s+', ' ', cleaned).strip('. ')
        return cleaned

    @staticmethod
    def get_profile_path(profiles_dir: str, name: str) -> str:
        safe = ProfileManager.sanitize_name(name)
        if not safe:
            raise ValueError("Nome de perfil inválido.")
        return os.path.join(profiles_dir, f"{safe}.json")

    @staticmethod
    def list_profiles(profiles_dir: str) -> list[str]:
        """Returns sorted list of saved profile names (without .json extension)."""
        if not os.path.isdir(profiles_dir):
            return []
        names = []
        for entry in os.listdir(profiles_dir):
            if entry.lower().endswith('.json'):
                names.append(os.path.splitext(entry)[0])
        names.sort(key=str.lower)
        return names

    @staticmethod
    def save_profile(filepath: str, data: dict) -> bool:
        """Saves configuration data dictionary to a JSON file."""
        try:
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

            if not isinstance(data, dict):
                return None
            return data
        except Exception as e:
            print(f"[ProfileManager] Erro ao ler perfil: {e}")
            return None

    @staticmethod
    def duplicate_profile(profiles_dir: str, src_name: str, new_name: str) -> bool:
        """Duplicates an existing named profile under a new name."""
        try:
            src_path = ProfileManager.get_profile_path(profiles_dir, src_name)
            dst_path = ProfileManager.get_profile_path(profiles_dir, new_name)
            if not os.path.exists(src_path) or os.path.exists(dst_path):
                return False
            os.makedirs(profiles_dir, exist_ok=True)
            shutil.copy2(src_path, dst_path)
            return True
        except Exception:
            return False

    @staticmethod
    def rename_profile(profiles_dir: str, old_name: str, new_name: str) -> bool:
        """Renames an existing named profile."""
        try:
            old_path = ProfileManager.get_profile_path(profiles_dir, old_name)
            new_path = ProfileManager.get_profile_path(profiles_dir, new_name)
            if not os.path.exists(old_path) or os.path.exists(new_path):
                return False
            os.rename(old_path, new_path)
            return True
        except Exception:
            return False

    @staticmethod
    def delete_profile(profiles_dir: str, name: str) -> bool:
        """Deletes a named profile file."""
        try:
            path = ProfileManager.get_profile_path(profiles_dir, name)
            if not os.path.exists(path):
                return False
            os.remove(path)
            return True
        except Exception:
            return False
