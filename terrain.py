import plotly.graph_objects as go
import rioxarray
import xarray as xr
import numpy as np
import glob
import os
from rasterio.enums import Resampling
from pyproj import Transformer
from terrain_config import TerrainConfig


def download_terrain_from_huggingface():
    #Download terrain data from Hugging Face if configured
    if not TerrainConfig.USE_HUGGINGFACE:
        return False
    
    try:
        from huggingface_hub import snapshot_download
        print(f"Downloading terrain data from Hugging Face...")
        print(f"Repository: {TerrainConfig.HF_REPO_ID}")
        
        snapshot_download(
            repo_id=TerrainConfig.HF_REPO_ID,
            repo_type="dataset",
            token=TerrainConfig.HF_TOKEN,
            local_dir=TerrainConfig.LOCAL_FOLDER,
            local_dir_use_symlinks=False
        )
        
        print(f"Terrain data downloaded to {TerrainConfig.LOCAL_FOLDER}")
        return True
        
    except ImportError:
        print("huggingface_hub not installed. Install with: pip install huggingface_hub")
        return False
    except Exception as e:
        print(f"Error downloading from Hugging Face: {e}")
        return False


class TerrainData:
    def __init__(self, parent_folder=None, downsample_factor=30):
        
        #Initialize terrain data with automatic downsampling
            
        if parent_folder is None: #Path to terrain data folder
            parent_folder = TerrainConfig.LOCAL_FOLDER
            
            if TerrainConfig.USE_HUGGINGFACE:
                if not os.path.exists(parent_folder) or not os.listdir(parent_folder):
                    print("Cloud mode enabled - downloading terrain data...")
                    download_terrain_from_huggingface()
        
        self.parent_folder = parent_folder
        self.downsample_factor = downsample_factor #downsample_factor:30 = ~30x smaller files
        self.subfolders = [f.path for f in os.scandir(parent_folder) if f.is_dir()]
        self.tif_files = glob.glob(os.path.join(parent_folder, "**/*.tif"), recursive=True)
        
        if not self.tif_files:
            raise ValueError(f"No .tif files found in {parent_folder}")
        
        print(f"Building unified meshgrid (downsampling by {downsample_factor}x for memory efficiency)...")
        
        new_resolution = 40 * downsample_factor
        
        ds = xr.open_mfdataset(self.tif_files, chunks={'x': 1024, 'y': 1024}, engine="rasterio")
        merged = ds.rio.reproject(ds.rio.crs, resolution=new_resolution, resampling=Resampling.bilinear).compute()
        data = merged.to_array().squeeze()
        
        self.z, self.x, self.y = data.values, data.x.values, data.y.values
        self.x_offset, self.y_offset = np.median(self.x), np.median(self.y)
        
        original_size = len(self.tif_files) * 100
        downsampled_size = original_size / (downsample_factor ** 2)
        print(f"Memory reduction: ~{downsample_factor**2:.0f}x smaller ({downsampled_size:.1f}MB estimated)")
        
        self.transformer = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)
        self.folder_bounds = {}
        
        for folder in self.subfolders:
            folder_name = os.path.basename(folder)
            # Remove " - DGM1" suffix from folder names
            folder_name_clean = folder_name.replace(' - DGM1', '')
            f_tifs = glob.glob(os.path.join(folder, "*.tif"))
            f_tfws = glob.glob(os.path.join(folder, "*.tfw"))
            
            print(f"Processing: {folder_name_clean}")
            
            if f_tifs:
                f_ds = xr.open_dataset(f_tifs[0], engine="rasterio")
                b = f_ds.rio.bounds()
                
                center_lat, center_lon = None, None
                if f_tfws:
                    center_lat, center_lon = self.read_tfw_center(f_tfws[0])
                
                self.folder_bounds[folder_name_clean] = {
                    'bounds': [b[0]-self.x_offset, b[2]-self.x_offset, 
                              b[1]-self.y_offset, b[3]-self.y_offset],
                    'tif_files': f_tifs,
                    'center_lat': center_lat,
                    'center_lon': center_lon
                }
        
        print(f"Loaded {len(self.folder_bounds)} grid regions\n")
    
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
    
    def get_terrain_surface_data(self, downsample=1):
        #Get terrain data
        z_ds = self.z[::downsample, ::downsample]
        x_ds = (self.x - self.x_offset)[::downsample]
        y_ds = (self.y - self.y_offset)[::downsample]
        z_clean = np.nan_to_num(z_ds, nan=np.nanmin(z_ds))
        return x_ds, y_ds, z_clean
    
    def get_folder_surface_data(self, folder_name, downsample=1):
        #Get specific folder terrain data with automatic downsampling
        if folder_name not in self.folder_bounds:
            return None, None, None
        
        tif_files = self.folder_bounds[folder_name]['tif_files']
        try:
            new_resolution = 40 * self.downsample_factor
            
            ds = xr.open_mfdataset(tif_files, chunks={'x': 512, 'y': 512}, engine="rasterio")
            merged = ds.rio.reproject(ds.rio.crs, resolution=new_resolution, resampling=Resampling.bilinear).compute()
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
        #Get latitude and longitude for a grid region
        if grid_name == 'full_view' or grid_name not in self.folder_bounds:
            return None, None
        
        bounds_data = self.folder_bounds[grid_name]
        lat = bounds_data.get('center_lat')
        lon = bounds_data.get('center_lon')
        return lat, lon
    
    def get_grid_options(self):
        #Get dropdown options for all grids
        options = [{'label': 'Full View', 'value': 'full_view'}]
        options += [{'label': name, 'value': name} for name in sorted(self.folder_bounds.keys())]
        return options


def create_terrain_figure(terrain_data, selected_grid):
    #Create a 3D terrain figure for the given grid selection
    print(f"\nCreating figure for: {selected_grid}")
    
    x, y, z = terrain_data.get_terrain_surface_data(downsample=1)
    title = f"{selected_grid}" if selected_grid != 'full_view' else "Full View"
    
    colorscale = [
        [0.0, '#1a5f3f'],   # Dark green (valleys)
        [0.15, '#2d7a4f'],  # Forest green
        [0.25, '#4a9560'],  # Medium green
        [0.35, '#6bb070'],  # Light green
        [0.45, '#8fc880'],  # Grass green
        [0.55, '#b5d89b'],  # Light grass
        [0.65, '#c9d5a8'],  # Beige-green
        [0.75, '#d4c5a0'],  # Light brown
        [0.85, '#c9b393'],  # Brown
        [0.92, '#b8a589'],  # Dark brown
        [1.0, '#e8e8e8']    # Light gray (peaks)
    ]
    
    fig = go.Figure()
    
    z_min, z_max = np.nanmin(z), np.nanmax(z)
    z_range = z_max - z_min
    
    if z_range < 20:
        contour_size = 1
    elif z_range < 50:
        contour_size = 2
    elif z_range < 100:
        contour_size = 5
    else:
        contour_size = 10
    
    if z_range < 50:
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
        lighting=dict(ambient=0.4, diffuse=0.8, specular=0.2, roughness=0.8, fresnel=0.1),
        lightposition=dict(x=3000, y=3000, z=8000),
        contours=dict(
            z=dict(show=True, usecolormap=False, color='rgba(60, 60, 60, 0.4)',
                   highlightcolor="rgba(40, 40, 40, 0.6)", project=dict(z=True),
                   width=2, size=contour_size),
            x=dict(show=False), y=dict(show=False)
        ),
        hovertemplate='Elevation: %{surfacecolor:.1f}m<extra></extra>'
    ))
    
    if selected_grid != 'full_view' and selected_grid in terrain_data.folder_bounds:
        # Get the terrain data for this grid
        x_grid, y_grid, z_grid = terrain_data.get_folder_surface_data(selected_grid, downsample=1)
        
        if x_grid is not None and y_grid is not None:
            x_min, x_max = x_grid.min(), x_grid.max()
            y_min, y_max = y_grid.min(), y_grid.max()
            
            # Create vertical walls around the boundary 
            z_bottom = z_min * 1.5
            z_top = z_max * 1.5 + (z_max - z_min) * 0.3  # 30% taller than terrain
            
            # Create 4 vertical walls (one for each side)
            walls = [
                # Front wall (y_min)
                ([x_min, x_max, x_max, x_min, x_min], [y_min]*5, [z_bottom, z_bottom, z_top, z_top, z_bottom]),
                # Back wall (y_max)
                ([x_min, x_max, x_max, x_min, x_min], [y_max]*5, [z_bottom, z_bottom, z_top, z_top, z_bottom]),
                # Left wall (x_min)
                ([x_min]*5, [y_min, y_max, y_max, y_min, y_min], [z_bottom, z_bottom, z_top, z_top, z_bottom]),
                # Right wall (x_max)
                ([x_max]*5, [y_min, y_max, y_max, y_min, y_min], [z_bottom, z_bottom, z_top, z_top, z_bottom]),
            ]
            
            for wall_x, wall_y, wall_z in walls:
                fig.add_trace(go.Scatter3d(
                    x=wall_x, y=wall_y, z=wall_z,
                    mode='lines',
                    line=dict(color='red', width=8),
                    showlegend=False,
                    hoverinfo='skip'
                ))
    
    fig.update_layout(
        title=dict(text=title, font=dict(size=20), x=0.5, xanchor='center'),
        scene=dict(
            xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False),
            camera=dict(eye=dict(x=1.8, y=1.8, z=1.3), center=dict(x=0, y=0, z=-0.1)),
            aspectmode='data', bgcolor='#e8f4f8'
        ),
        height=650,  # Match container height exactly
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor='white',
        autosize=False  # Prevent auto-resizing
    )
    
    return fig


# prevent double initialization
_terrain_instance = None
_terrain_loading = False

def get_terrain_instance():
    #get the terrain singleton instance
    global _terrain_instance, _terrain_loading
    
    if _terrain_instance is not None:
        return _terrain_instance
    
    if _terrain_loading:
        # Prevent recursive loading
        raise RuntimeError("Terrain is already being loaded")
    
    _terrain_loading = True
    
    
    config = TerrainConfig.get_config()
    print(f"Configuration:")
    print(f"Use Hugging Face: {config['use_hf']}")
    print(f"Local folder: {config['local_folder']}")
    if config['use_hf']:
        print(f"HF Repository: {config['hf_repo']}")
    
    _terrain_instance = TerrainData(downsample_factor=30)
    
    _terrain_loading = False
    return _terrain_instance


# Initialize on first import
terrain = get_terrain_instance()