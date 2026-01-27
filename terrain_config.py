"""
Configuration file for Terrain Module
Keeps sensitive credentials separate from main code
"""

class TerrainConfig:
    """Configuration storage for terrain data sources"""
    
    # Hugging Face settings
    USE_HUGGINGFACE = True  # ✓ ENABLED for cloud data
    HF_REPO_ID = "Kushal-DS/FuldaTerrain"
    HF_TOKEN = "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"
    
    # Local settings
    LOCAL_FOLDER = "TerrainData"
    
    @classmethod
    def set_hf_token(cls, token):
        """Set custom Hugging Face token"""
        cls.HF_TOKEN = token
    
    @classmethod
    def use_huggingface(cls, enabled=True):
        """Enable or disable Hugging Face mode"""
        cls.USE_HUGGINGFACE = enabled
    
    @classmethod
    def set_local_folder(cls, folder_path):
        """Set custom local data folder"""
        cls.LOCAL_FOLDER = folder_path
    
    @classmethod
    def get_config(cls):
        """Get current configuration"""
        return {
            'use_hf': cls.USE_HUGGINGFACE,
            'hf_repo': cls.HF_REPO_ID,
            'local_folder': cls.LOCAL_FOLDER
        }