from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import PureWindowsPath  # Wine uses Windows-style paths

class Settings(BaseSettings):
    # Defaults match what the Dockerfile put under Wine
    jrs_lib_dir: str = r"C:\dlls"
    jrs_lib_name: str = "JRS_32.dll"
    jrs_callconv: str = "stdcall"  # or "cdecl" if your DLL uses it

    # Optional: toggle a Wine runner strategy later if you add it
    use_wine_runner: bool = False
    win_python: str = r"C:\Python311\python.exe"
    runner_script: str = r"C:\runner\jrs_runner.py"

    model_config = SettingsConfigDict(
        env_prefix="JRS_",   # JRS_LIB_DIR, JRS_LIB_NAME, JRS_CALLCONV, etc.
        env_file=".env",     # if present in /app it will be loaded
        extra="ignore",
    )

    @property
    def full_path(self) -> str:
        # Build a Windows-style path for Wine
        return str(PureWindowsPath(self.jrs_lib_dir) / self.jrs_lib_name)

@lru_cache
def get_settings() -> Settings:
    return Settings()
