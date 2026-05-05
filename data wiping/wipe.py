import os
from pathlib import Path


def secure_delete(file_path: str, passes: int = 3):
    """Securely delete a file using multi-pass overwrite."""
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    file_size = path.stat().st_size
    
    try:
        with open(path, "r+b") as f:
            for pass_num in range(1, passes + 1):
                f.seek(0)
                f.write(os.urandom(file_size))
                f.flush()
                os.fsync(f.fileno())
                yield pass_num
        
        # Rename and delete
        temp_name = str(path.parent / f".wipe_{os.urandom(8).hex()}")
        path.rename(temp_name)
        Path(temp_name).unlink()
        
    except Exception as e:
        raise RuntimeError(f"Secure delete failed: {str(e)}")
