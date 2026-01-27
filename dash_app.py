from dash import Dash, html, dcc, callback, Output, Input, State, ctx, ALL
import global_vars
import subfile
global_vars.init()
subfile.define("")
from build_plots import plot_temp_graph, plot_rain_graph
import data_merging
import data_fetching as api

# Import terrain module
import terrain as terrain_module

# Initial data load
data_merging.init_daily_fetch()

app = Dash(
    __name__,
    external_scripts=["https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"],
    suppress_callback_exceptions=True  # Allow callbacks to dynamic components
)

# Get terrain grid options
grid_options = terrain_module.terrain.get_grid_options()

# LAYOUT 

title_row = html.H1(
    "Interactive Weather Dashboard",
    className="font-bold text-4xl",
)

api_row = html.Div(
    [
        dcc.Input(
            id="api_key",
            placeholder="Enter meteoblue api key, if none is provided the given api key is used ",
            className="rounded-sm border-gray-200 border-1 border-solid flex-2",
        ),
        html.Div(id="api_display", className="flex-1"),
    ],
    className="flex gap-8",
)

filters_row1 = html.Div(
    [
        html.Div(
            dcc.RadioItems(
                id="selected-content-type",
                options=["daily", "hourly"],
                value="daily",
            ),
            className="flex-1",
        ),
    ],
    className="col-span-1 col-start-1",
)

# Initialize with daily dates
initial_dates = data_merging.get_dates_for_daily()
filters_row2 = html.Div(
    dcc.Dropdown(
        id="selected-period",
        options=initial_dates,
        value=initial_dates[0] if initial_dates else None,
    ),
    className="col-span-1 col-start-2 flex-1",
)

filters_aggregated = html.Div([filters_row1, filters_row2], className="grid grid-cols-6 gap 4")

chart_row = html.Div(
    [
        dcc.Graph(id="plotly-chart-temp"),
        dcc.Graph(id="plotly-chart-rain")
    ]
)

# Terrain section
terrain_section = html.Div(
    [
        html.H2("🏔️ 3D Terrain Location Selector", className="font-bold text-2xl mb-4"),
        html.Div(
            [
                html.Div(
                    [
                        html.Label("Select Location:", className="font-semibold mb-2 block"),
                        dcc.Dropdown(
                            id='grid-dropdown',
                            options=grid_options,
                            value='full_view',
                            className="mb-4"
                        ),
                    ],
                    className="flex-1 mr-4"
                ),
                html.Div(
                    id='location-info',
                    className="flex-1 p-4 bg-blue-50 rounded-lg border-2 border-blue-300"
                ),
                html.Button(
                    '↺ Reset View',
                    id='reset-btn',
                    n_clicks=0,
                    className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 ml-4"
                ),
            ],
            className="flex items-start mb-4"
        ),
        dcc.Graph(
            id='terrain-3d',
            style={'height': '500px'},
            config={'displayModeBar': True, 'displaylogo': False}
        ),
        html.Div(
            [
                html.H3(
                    f"Available Locations ({len(terrain_module.terrain.folder_bounds)})",
                    className="font-semibold text-lg mb-3"
                ),
                html.Div(
                    [
                        html.Button(
                            name,
                            id={'type': 'grid-btn', 'index': name},
                            n_clicks=0,
                            className="bg-blue-500 text-white px-3 py-2 rounded hover:bg-blue-600 text-sm m-1"
                        )
                        for name in sorted(terrain_module.terrain.folder_bounds.keys())
                    ],
                    className="flex flex-wrap gap-1"
                ),
            ],
            className="mt-4"
        ),
        dcc.Store(id='selected-grid-store', data='full_view'),
        dcc.Store(id='location-key-store', data=api.get_location_key()),  # Store current location key
    ],
    className="mt-8 p-6 bg-gray-50 rounded-lg"
)

app.layout = html.Div(
    [
        title_row,
        api_row,
        filters_aggregated,
        chart_row,
        terrain_section,
    ],
    className="container mx-auto px-4 mt-8 flex flex-col gap-8",
)


# CALLBACKS

@callback(
    Output("api_display", "children"),
    Input("api_key", "value"),
)
def greet_name(api_key):
    std_api_key = global_vars.VARS["api_key"]
    subfile.define(api_key)
    custom_api_key = global_vars.VARS["custom_api_key"]
    return f"current api key used: {custom_api_key}!" if custom_api_key else f"Std api key is used: {std_api_key}"


@callback(
    Output("selected-period", "options"),
    Output("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),  # Reload dates when location changes
)
def update_period_options(content_type, location_key):
    # Reload dates for current location
    dates = data_merging.get_dates_for_hourly()
    dates_aggregated = data_merging.get_dates_for_daily()
    
    if content_type == "daily":
        return dates_aggregated, dates_aggregated[0] if dates_aggregated else None
    else:
        return dates, dates[0] if dates else None


@callback(
    Output("plotly-chart-temp", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),  # Trigger on location change
    prevent_initial_call=True
)
def build_plotly_figure_temp(period, content_type, location_key):
    if not period:
        # Return empty figure if no period selected
        import plotly.graph_objects as go
        return go.Figure()
    
    fig = plot_temp_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-rain", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),  # Trigger on location change
    prevent_initial_call=True
)
def build_plotly_figure_rain(period, content_type, location_key):
    if not period:
        # Return empty figure if no period selected
        import plotly.graph_objects as go
        return go.Figure()
    
    fig = plot_rain_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


# TERRAIN CALLBACKS

@callback(
    Output('location-info', 'children'),
    Output('api_key', 'placeholder'),
    Output('location-key-store', 'data'),  # Update location key to trigger chart refresh
    Input('selected-grid-store', 'data'),
)
def update_location_info(selected_grid):
    """Update location display and API coordinates"""
    
    if selected_grid == 'full_view':
        location_display = html.Div([
            html.H4("📍 Full View", className="font-semibold text-lg mb-2"),
            html.P("Showing entire terrain - using default weather location", className="text-gray-600"),
        ])
        placeholder = "Enter meteoblue api key, if none is provided the given api key is used"
        return location_display, placeholder, api.get_location_key()
    
    # Get location from terrain
    lat, lon = terrain_module.terrain.get_location_info(selected_grid)
    
    if lat and lon:
        # UPDATE API LOCATION AND FETCH NEW DATA
        print(f"\n{'='*50}")
        print(f"LOCATION CHANGED TO: {selected_grid}")
        print(f"{'='*50}")
        
        api.update_location_from_terrain(lat, lon)
        data_merging.init_daily_fetch()  # Fetch and process data for new location
        
        new_location_key = api.get_location_key()
        print(f"New location key: {new_location_key}")
        print(f"{'='*50}\n")
        
        location_display = html.Div([
            html.H4(f"📍 {selected_grid}", className="font-semibold text-lg mb-2"),
            html.Div([
                html.Div([html.Strong("Latitude: "), html.Span(f"{lat:.6f}°")]),
                html.Div([html.Strong("Longitude: "), html.Span(f"{lon:.6f}°")]),
                html.Div([
                    html.Span("✓ Weather data loaded for this location", 
                             className="text-green-600 text-sm mt-2 block font-semibold")
                ]),
            ])
        ])
        placeholder = f"API Location: {selected_grid} | Lat: {lat:.4f}°, Lon: {lon:.4f}°"
        
        return location_display, placeholder, new_location_key
    else:
        location_display = html.Div([
            html.H4(f"📍 {selected_grid}", className="font-semibold text-lg mb-2"),
            html.P("⚠️ No coordinates available", className="text-red-500"),
        ])
        placeholder = "Enter meteoblue api key, if none is provided the given api key is used"
        return location_display, placeholder, api.get_location_key()


@callback(
    Output('terrain-3d', 'figure'),
    Input('selected-grid-store', 'data')
)
def update_terrain(selected_grid):
    """Update the 3D terrain visualization"""
    return terrain_module.create_terrain_figure(terrain_module.terrain, selected_grid)


@callback(
    Output('selected-grid-store', 'data'),
    Output('grid-dropdown', 'value'),
    Input('grid-dropdown', 'value'),
    Input('reset-btn', 'n_clicks'),
    Input({'type': 'grid-btn', 'index': ALL}, 'n_clicks'),
    State('selected-grid-store', 'data'),
    prevent_initial_call=False
)
def update_selection(dropdown_val, reset_clicks, grid_btn_clicks, current_selection):
    """Handle terrain location selection from dropdown or buttons"""
    triggered = ctx.triggered_id
    
    if triggered == 'reset-btn':
        return 'full_view', 'full_view'
    
    if triggered == 'grid-dropdown':
        return dropdown_val, dropdown_val
    
    if isinstance(triggered, dict) and triggered.get('type') == 'grid-btn':
        grid_name = triggered['index']
        return grid_name, grid_name
    
    return current_selection if current_selection else 'full_view', dropdown_val


# MAIN

if __name__ == "__main__":
    print("\n" + "="*70)
    print("WEATHER DASHBOARD WITH TERRAIN LOCATION SELECTOR")
    print("="*70)
    print(f"✓ Weather data loaded")
    print(f"✓ Terrain data loaded: {len(terrain_module.terrain.folder_bounds)} locations")
    print("\n🚀 Starting server at http://127.0.0.1:8050")
    print("\n💡 How it works:")
    print("  1. Select a terrain location from dropdown or buttons")
    print("  2. API coordinates update automatically")
    print("  3. Weather data fetches for new location")
    print("  4. Charts refresh with new location data")
    print("="*70 + "\n")
    app.run(debug=True)