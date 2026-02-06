"""
Terrain Module - Provides terrain data and location info for the dashboard
NOW WITH: Cloud storage support via Hugging Face + Local fallback
"""
import plotly.graph_objects as go
import rioxarray
import xarray as xr
import numpy as np
import glob
import os
from rasterio.enums import Resampling
from pyproj import Transformer
from terrain_config import TerrainConfig  # ✓ NOW IMPORTED


def download_terrain_from_huggingface():
    """Download terrain data from Hugging Face if configured"""
    if not TerrainConfig.USE_HUGGINGFACE:
        return False
    
    try:
        from huggingface_hub import snapshot_download
        
        print(f" Downloading terrain data from Hugging Face...")
        print(f"   Repository: {TerrainConfig.HF_REPO_ID}")
        
        # Download to local folder
        snapshot_download(
            repo_id=TerrainConfig.HF_REPO_ID,
            repo_type="dataset",
            token=TerrainConfig.HF_TOKEN,
            local_dir=TerrainConfig.LOCAL_FOLDER,
            local_dir_use_symlinks=False
        )
        
        print(f"✓ Terrain data downloaded to {TerrainConfig.LOCAL_FOLDER}")
        return True
        
    except ImportError:
        print(" huggingface_hub not installed. Install with: pip install huggingface_hub")
        return False
    except Exception as e:
        print(f" Error downloading from Hugging Face: {e}")
        return False


class TerrainData:
    def __init__(self, parent_folder=None):
        # Use config if no folder provided
        if parent_folder is None:
            parent_folder = TerrainConfig.LOCAL_FOLDER
            
            # Try to download from HuggingFace if enabled
            if TerrainConfig.USE_HUGGINGFACE:
                if not os.path.exists(parent_folder) or not os.listdir(parent_folder):
                    print("Cloud mode enabled - downloading terrain data...")
                    download_terrain_from_huggingface()
        
        self.parent_folder = parent_folder
        self.subfolders = [f.path for f in os.scandir(parent_folder) if f.is_dir()]
        self.tif_files = glob.glob(os.path.join(parent_folder, "**/*.tif"), recursive=True)
        
        if not self.tif_files:
            raise ValueError(f"No .tif files found in {parent_folder}")
        
        print("Building unified meshgrid...")
        ds = xr.open_mfdataset(self.tif_files, chunks={'x': 1024, 'y': 1024}, engine="rasterio")
        merged = ds.rio.reproject(ds.rio.crs, resolution=40, resampling=Resampling.bilinear).compute()
        data = merged.to_array().squeeze()
        
        self.z, self.x, self.y = data.values, data.x.values, data.y.values
        self.x_offset, self.y_offset = np.median(self.x), np.median(self.y)
        
        self.transformer = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)
        self.folder_bounds = {}
        
        for folder in self.subfolders:
            folder_name = os.path.basename(folder)
            f_tifs = glob.glob(os.path.join(folder, "*.tif"))
            f_tfws = glob.glob(os.path.join(folder, "*.tfw"))
            
            print(f"Processing: {folder_name}")
            
            if f_tifs:
                f_ds = xr.open_dataset(f_tifs[0], engine="rasterio")
                b = f_ds.rio.bounds()
                
                center_lat, center_lon = None, None
                if f_tfws:
                    center_lat, center_lon = self.read_tfw_center(f_tfws[0])
                
                self.folder_bounds[folder_name] = {
                    'bounds': [b[0]-self.x_offset, b[2]-self.x_offset, 
                              b[1]-self.y_offset, b[3]-self.y_offset],
                    'tif_files': f_tifs,
                    'center_lat': center_lat,
                    'center_lon': center_lon
                }
        
        print(f"✓ Loaded {len(self.folder_bounds)} grid regions\n")
    
    def read_tfw_center(self, tfw_file):
        try:
            with open(tfw_file, 'r') as f:
                lines = f.readlines()
            x_ul = float(lines[4].strip())
            y_ul = float(lines[5].strip())
            lon, lat = self.transformer.transform(x_ul, y_ul)
            return lat, lon
        except:
            return None, None
    
    def get_terrain_surface_data(self, downsample=3):
        z_ds = self.z[::downsample, ::downsample]
        x_ds = (self.x - self.x_offset)[::downsample]
        y_ds = (self.y - self.y_offset)[::downsample]
        z_clean = np.nan_to_num(z_ds, nan=np.nanmin(z_ds))
        return x_ds, y_ds, z_clean
    
    def get_folder_surface_data(self, folder_name, downsample=1):
        if folder_name not in self.folder_bounds:
            return None, None, None
        
        tif_files = self.folder_bounds[folder_name]['tif_files']
        try:
            ds = xr.open_mfdataset(tif_files, chunks={'x': 512, 'y': 512}, engine="rasterio")
            merged = ds.rio.reproject(ds.rio.crs, resolution=40, resampling=Resampling.bilinear).compute()
            data = merged.to_array().squeeze()
            
            z_folder = data.values
            x_folder = data.x.values - self.x_offset
            y_folder = data.y.values - self.y_offset
            
            z_ds = z_folder[::downsample, ::downsample]
            x_ds = x_folder[::downsample]
            y_ds = y_folder[::downsample]
            z_clean = np.nan_to_num(z_ds, nan=np.nanmin(z_ds))
            
            return x_ds, y_ds, z_clean
        except Exception as e:
            print(f"Error loading {folder_name}: {e}")
            return None, None, None
    
    def get_location_info(self, grid_name):
        """Get latitude and longitude for a grid region"""
        if grid_name == 'full_view' or grid_name not in self.folder_bounds:
            return None, None
        
        bounds_data = self.folder_bounds[grid_name]
        lat = bounds_data.get('center_lat')
        lon = bounds_data.get('center_lon')
        return lat, lon
    
    def get_grid_options(self):
        """Get dropdown options for all grids"""
        options = [{'label': 'Full View', 'value': 'full_view'}]
        options += [{'label': name, 'value': name} for name in sorted(self.folder_bounds.keys())]
        return options


def create_terrain_figure(terrain_data, selected_grid):
    """Create a 3D terrain figure for the given grid selection"""
    print(f"\n>>> Creating figure for: {selected_grid}")
    
    # Get data
    if selected_grid == 'full_view':
        x, y, z = terrain_data.get_terrain_surface_data(downsample=3)
        title = "Full Terrain View"
        # Land-based earth tones - no water colors
        colorscale = [
            [0.0, '#4a6b3a'],   # Dark green fields (lowest)
            [0.1, '#5a7b4a'],   # Forest green
            [0.2, '#6a8b5a'],   # Medium green
            [0.3, '#7a9b6a'],   # Light green fields
            [0.4, '#8aab7a'],   # Light grass
            [0.5, '#9bbb8b'],   # Very light green
            [0.6, '#acc99b'],   # Pale yellow-green
            [0.7, '#bdd5ab'],   # Light beige-green
            [0.8, '#cfd8b8'],   # Tan-beige
            [0.9, '#e1d6c2'],   # Pale tan
            [1.0, '#f3e4d2']    # Cream/sandy (highest)
        ]
    else:
        x, y, z = terrain_data.get_folder_surface_data(selected_grid, downsample=1)
        if x is None:
            x, y, z = terrain_data.get_terrain_surface_data(downsample=3)
            title = f"{selected_grid} (Loading...)"
            # Land-based earth tones
            colorscale = [
                [0.0, '#4a6b3a'],
                [0.1, '#5a7b4a'],
                [0.2, '#6a8b5a'],
                [0.3, '#7a9b6a'],
                [0.4, '#8aab7a'],
                [0.5, '#9bbb8b'],
                [0.6, '#acc99b'],
                [0.7, '#bdd5ab'],
                [0.8, '#cfd8b8'],
                [0.9, '#e1d6c2'],
                [1.0, '#f3e4d2']
            ]
        else:
            title = f"Terrain: {selected_grid}"
            # 🎨 EXCITING VIBRANT TOPOGRAPHIC COLORS 🎨
            colorscale = [
                [0.0, '#0a3d2e'],   # Deep forest shadow
                [0.05, '#1a5239'],  # Dark emerald
                [0.10, '#2a6744'],  # Rich forest green
                [0.15, '#3a7c4f'],  # Deep green
                [0.20, '#4a915a'],  # Forest green
                [0.25, '#5aa665'],  # Vibrant green
                [0.30, '#6abb70'],  # Spring green
                [0.35, '#7dd07b'],  # Fresh green
                [0.40, '#90e586'],  # Bright lime
                [0.45, '#a8ed99'],  # Light lime
                [0.50, '#c0f5ac'],  # Pale lime
                [0.55, '#d8fdbf'],  # Yellow-green
                [0.60, '#f0ffd2'],  # Pale yellow
                [0.65, '#fff4a0'],  # Bright yellow
                [0.70, '#ffe070'],  # Golden yellow
                [0.75, '#ffcc40'],  # Rich gold
                [0.80, '#ffb010'],  # Orange-gold
                [0.85, '#ff8c00'],  # Vibrant orange
                [0.90, '#e86e20'],  # Burnt orange
                [0.95, '#d15030'],  # Terracotta
                [1.0, '#ba3240']    # Deep red
            ]
    
    # Create figure
    fig = go.Figure()
    
    # Calculate appropriate contour interval based on elevation range
    z_min, z_max = np.nanmin(z), np.nanmax(z)
    z_range = z_max - z_min
    
    # Adaptive contour spacing for better elevation visualization
    if z_range < 20:  # Very flat terrain
        contour_size = 1  # 1m intervals
    elif z_range < 50:  # Moderately flat
        contour_size = 2  # 2m intervals
    elif z_range < 100:
        contour_size = 5  # 5m intervals
    else:
        contour_size = 10  # 10m intervals for larger ranges
    
    # For flat terrain with small elevation changes, enhance color sensitivity
    if z_range < 50:  # Less than 50m variation - typical for flat grids
        # Normalize to use full color spectrum
        z_normalized = (z - z_min) / z_range if z_range > 0 else z
        use_normalized = True
    else:
        z_normalized = z
        use_normalized = False
    
    fig.add_trace(go.Surface(
        x=x, y=y, z=z * 1.5,
        surfacecolor=z_normalized if use_normalized else z,
        colorscale=colorscale,
        showscale=True,
        colorbar=dict(title="Elevation (m)", len=0.7, thickness=20),
        lighting=dict(
            ambient=0.4,      # Increased ambient light for better visibility
            diffuse=0.8,      # Slightly reduced diffuse for softer shadows
            specular=0.2,     # Reduced specular for less shine (more natural)
            roughness=0.8,    # Increased roughness for matte earth surface
            fresnel=0.1       # Reduced fresnel for less edge highlighting
        ),
        lightposition=dict(x=3000, y=3000, z=8000),  # More natural sun angle
        contours=dict(
            z=dict(
                show=True,
                usecolormap=False,  # Use solid color for clearer isobars
                color='rgba(60, 60, 60, 0.4)',  # Dark gray contour lines
                highlightcolor="rgba(40, 40, 40, 0.6)",
                project=dict(z=True),
                width=2,
                size=contour_size  # Adaptive interval based on terrain
            ),
            x=dict(show=False),
            y=dict(show=False)
        ),
        hovertemplate='Elevation: %{surfacecolor:.1f}m<extra></extra>'
    ))
    
    # Camera setup
    if selected_grid != 'full_view' and selected_grid in terrain_data.folder_bounds:
        camera = dict(eye=dict(x=1.2, y=1.2, z=1.0), center=dict(x=0, y=0, z=-0.2))
    else:
        camera = dict(eye=dict(x=1.8, y=1.8, z=1.3), center=dict(x=0, y=0, z=-0.1))
    
    fig.update_layout(
        title=dict(text=title, font=dict(size=20), x=0.5, xanchor='center'),
        scene=dict(
            xaxis=dict(title='', showticklabels=False, showgrid=False, visible=False),
            yaxis=dict(title='', showticklabels=False, showgrid=False, visible=False),
            zaxis=dict(title='', showticklabels=False, showgrid=False, visible=False),
            camera=camera,
            aspectmode='data',
            bgcolor='#e8f4f8'
        ),
        height=600,
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor='white',
        plot_bgcolor='#e8f4f8'
    )
    
    print(f">>> Figure created successfully!\n")
    return fig


# Initialize terrain data (will be imported by dashboard)
print("="*70)
print("LOADING TERRAIN DATA...")
print("="*70)

# ✓ NOW USES CONFIG - supports both local and cloud storage
config = TerrainConfig.get_config()
print(f" Configuration:")
print(f"   Use Hugging Face: {config['use_hf']}")
print(f"   Local folder: {config['local_folder']}")
if config['use_hf']:
    print(f"   HF Repository: {config['hf_repo']}")

terrain = TerrainData()  # Will use config automatically

print(f"✓ Terrain module ready with {len(terrain.folder_bounds)} regions")
print("="*70 + "\n")