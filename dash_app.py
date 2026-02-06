from dash import Dash, html, dcc, callback, Output, Input, State, ctx, ALL
import pandas as pd
import global_vars
import subfile
global_vars.init()
subfile.define("")
from build_plots import (plot_temp_graph, plot_rain_graph, plot_wind_graph, 
                         plot_humidity_graph, plot_pressure_graph, plot_uv_graph,
                         plot_temp_range_graph)
import data_merging
import data_fetching as api
import terrain as terrain_module

data_merging.init_daily_fetch()

app = Dash(
    __name__,
    external_scripts=["https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"],
    suppress_callback_exceptions=True
)

grid_options = terrain_module.terrain.get_grid_options()

def create_weather_display(temp, precip, wind):
    #Helper to create weather info display
    return html.Div([
        html.Div([html.Strong("Temperature: "), html.Span(f"{temp:.1f}°C" if isinstance(temp, (int, float)) else temp)], className="mb-1"),
        html.Div([html.Strong("Precipitation: "), html.Span(f"{precip:.1f} mm" if isinstance(precip, (int, float)) else precip)], className="mb-1"),
        html.Div([html.Strong("Wind Speed: "), html.Span(f"{wind:.1f} km/h" if isinstance(wind, (int, float)) else wind)]),
    ], className="text-sm")

def get_weather_data_for_period(period, content_type):
    #get weather data for specific period
    try:
        if content_type == "daily":
            df_daily = data_merging.open_collected_data(1)
            if not df_daily.empty:
                start_str, end_str = period.split("/")
                start = pd.to_datetime(start_str)
                end = pd.to_datetime(end_str)
                mask = (df_daily["timeastimestamp"] >= start) & (df_daily["timeastimestamp"] <= end)
                df_filtered = df_daily[mask]
                
                if not df_filtered.empty:
                    temp = df_filtered['temperature_mean'].mean()
                    precip = df_filtered['precipitation'].sum()
                    wind = df_filtered['windspeed_mean'].mean()
                    return temp, precip, wind
        else:
            df_hourly = data_merging.open_collected_data(0)
            if not df_hourly.empty:
                from datetime import datetime, time
                d = datetime.strptime(period, "%Y-%m-%d").date()
                start_dt = datetime.combine(d, time(0, 0))
                end_dt = datetime.combine(d, time(23, 0))
                mask = (df_hourly["timeastimestamp"] >= start_dt) & (df_hourly["timeastimestamp"] <= end_dt)
                df_filtered = df_hourly[mask]
                
                if not df_filtered.empty:
                    temp = df_filtered['temperature'].mean()
                    precip = df_filtered['precipitation'].sum()
                    wind = df_filtered['windspeed'].mean()
                    return temp, precip, wind
    except:
        pass
    return 'N/A', 'N/A', 'N/A'

app.layout = html.Div([
    # Header
    html.Div([
        html.Div([
            html.H1("Weather Analytics Dashboard", className="text-4xl font-bold text-gray-900 tracking-tight"),
            html.P("Real-time meteorological data with 3D terrain visualization", className="text-gray-600 mt-2 text-lg"),
        ]),
        html.Div(id="location-info-badge", className="bg-white px-6 py-3 rounded-xl shadow-sm border border-gray-200"),
    ], className="bg-gradient-to-r from-blue-600 to-indigo-700 text-white px-8 py-8 rounded-2xl shadow-xl mb-8"),
    
    # Main Grid Layout - 3 columns
    html.Div([
        # left column - Controls & Terrain
        html.Div([
            # Control Panel Card
            html.Div([
                html.H2("Controls", className="text-xl font-bold text-gray-900 mb-6 pb-3 border-b-2 border-blue-500"),
                
                # Location Selector
                html.Div([
                    html.Label([
                        html.Span("📍", className="mr-2"),
                        "Location"
                    ], className="block text-sm font-semibold text-gray-700 mb-2"),
                    dcc.Dropdown(
                        id="grid-dropdown",
                        options=grid_options,
                        value='full_view',
                        className="mb-5",
                        clearable=False
                    ),
                ]),
                
                # Time Period
                html.Div([
                    html.Label([
                        html.Span("📅", className="mr-2"),
                        "Time Period"
                    ], className="block text-sm font-semibold text-gray-700 mb-2"),
                    dcc.Dropdown(
                        id="selected-period",
                        options=data_merging.get_dates_for_daily(),
                        value=data_merging.get_dates_for_daily()[0] if data_merging.get_dates_for_daily() else None,
                        className="mb-5",
                        clearable=False
                    ),
                ]),
                
                # Data Resolution
                html.Div([
                    html.Label([
                        html.Span("🔍", className="mr-2"),
                        "Data Resolution"
                    ], className="block text-sm font-semibold text-gray-700 mb-3"),
                    dcc.RadioItems(
                        id="selected-content-type",
                        options=[
                            {'label': html.Div([html.Span( className="mr-2"), "Daily View"], className="flex items-center"), 'value': 'daily'},
                            {'label': html.Div([html.Span( className="mr-2"), "Hourly View"], className="flex items-center"), 'value': 'hourly'}
                        ],
                        value="daily",
                        className="space-y-3 mb-5",
                        labelClassName="flex items-center px-4 py-2 bg-gray-50 rounded-lg hover:bg-gray-100 cursor-pointer transition-colors",
                        inputClassName="mr-3"
                    ),
                ]),
                
                html.Hr(className="my-5 border-gray-300"),
                
                # API Key
                html.Div([
                    html.Label([
                        html.Span("🔑", className="mr-2"),
                        "API Key (Optional)"
                    ], className="block text-sm font-semibold text-gray-700 mb-2"),
                    dcc.Input(
                        id="api_key",
                        placeholder="Enter custom Meteoblue API key",
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent",
                        type="password"
                    ),
                    html.Div(id="api_display", className="text-xs text-gray-600 mt-2 px-2"),
                ]),
                
            ], className="bg-white p-6 rounded-xl shadow-lg border border-gray-200 mb-6"),
            
            # 3D Terrain Card
            html.Div([
                html.Div([
                    html.H2("3D Terrain Visualization", className="text-xl font-bold text-gray-900 mb-2"),
                    html.P("Interactive location selector with elevation mapping", className="text-sm text-gray-600 mb-4"),
                ]),
                dcc.Graph(
                    id='terrain-3d',
                    style={'height': '520px'},
                    config={'displayModeBar': True, 'displaylogo': False}
                ),
                html.Div(id='location-info', className="mt-4 p-4 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg border border-blue-200"),
            ], className="bg-white p-6 rounded-xl shadow-lg border border-gray-200"),
            
        ], className="space-y-0"),
        
        # right column - All Charts (2 columns wide)
        html.Div([
            html.H2("Weather Metrics", className="text-2xl font-bold text-gray-900 mb-6"),
            
            # Row 1: Temperature & Precipitation
            html.Div([
                html.Div([
                    html.Div([
                        html.H3([html.Span("🌡️", className="mr-2"), "Temperature"], className="text-lg font-semibold text-gray-800 mb-3"),
                        dcc.Graph(id="plotly-chart-temp", config={'displayModeBar': False}, style={'height': '300px'}),
                    ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200 h-full"),
                ]),
                html.Div([
                    html.Div([
                        html.H3([html.Span("🌧️", className="mr-2"), "Precipitation"], className="text-lg font-semibold text-gray-800 mb-3"),
                        dcc.Graph(id="plotly-chart-rain", config={'displayModeBar': False}, style={'height': '300px'}),
                    ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200 h-full"),
                ]),
            ], className="grid grid-cols-2 gap-6 mb-6"),
            
            # Row 2: Wind & Humidity
            html.Div([
                html.Div([
                    html.Div([
                        html.H3([html.Span("💨", className="mr-2"), "Wind Speed"], className="text-lg font-semibold text-gray-800 mb-3"),
                        dcc.Graph(id="plotly-chart-wind", config={'displayModeBar': False}, style={'height': '300px'}),
                    ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200 h-full"),
                ]),
                html.Div([
                    html.Div([
                        html.H3([html.Span("💧", className="mr-2"), "Humidity"], className="text-lg font-semibold text-gray-800 mb-3"),
                        dcc.Graph(id="plotly-chart-humidity", config={'displayModeBar': False}, style={'height': '300px'}),
                    ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200 h-full"),
                ]),
            ], className="grid grid-cols-2 gap-6 mb-6"),
            
            # Row 3: Pressure & UV Index
            html.Div([
                html.Div([
                    html.Div([
                        html.H3([html.Span("🌀", className="mr-2"), "Atmospheric Pressure"], className="text-lg font-semibold text-gray-800 mb-3"),
                        dcc.Graph(id="plotly-chart-pressure", config={'displayModeBar': False}, style={'height': '300px'}),
                    ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200 h-full"),
                ]),
                html.Div([
                    html.Div([
                        html.H3([html.Span("☀️", className="mr-2"), "UV Index"], className="text-lg font-semibold text-gray-800 mb-3"),
                        dcc.Graph(id="plotly-chart-uv", config={'displayModeBar': False}, style={'height': '300px'}),
                    ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200 h-full"),
                ]),
            ], className="grid grid-cols-2 gap-6 mb-6"),
            
            # Row 4: Temperature Range (Full Width)
            html.Div([
                html.Div([
                    html.H3([html.Span("📈", className="mr-2"), "Daily Temperature Range"], className="text-lg font-semibold text-gray-800 mb-3"),
                    dcc.Graph(id="plotly-chart-temp-range", config={'displayModeBar': False}, style={'height': '300px'}),
                ], className="bg-white p-5 rounded-xl shadow-md border border-gray-200"),
            ]),
            
        ], className="col-span-2"),
        
    ], className="grid grid-cols-3 gap-6 max-w-[1920px] mx-auto"),
    
    # Hidden Stores
    dcc.Store(id='selected-grid-store', data='full_view'),
    dcc.Store(id='location-key-store', data=api.get_location_key()),
    
], className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8")


@callback(Output("api_display", "children"), Input("api_key", "value"))
def greet_name(api_key):
    std_api_key = global_vars.VARS["api_key"]
    subfile.define(api_key)
    custom_api_key = global_vars.VARS["custom_api_key"]
    return f"current api key used: {custom_api_key}!" if custom_api_key else f"Std api key is used: {std_api_key}"


@callback(
    Output("selected-period", "options"),
    Output("selected-period", "value"),
    Input("selected-content-type", "value"),
)
def update_period_options(content_type):
    dates = data_merging.get_dates_for_hourly() if content_type == "hourly" else data_merging.get_dates_for_daily()
    return dates, dates[0] if dates else None


@callback(
    Output("plotly-chart-temp", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_temp(period, content_type, location_key):
    if not period:
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading temp chart for location: {location_key}")
    fig = plot_temp_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-rain", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_rain(period, content_type, location_key):
    if not period:
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading rain chart for location: {location_key}")
    fig = plot_rain_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-wind", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_wind(period, content_type, location_key):
    if not period:
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading wind chart for location: {location_key}")
    fig = plot_wind_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-humidity", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_humidity(period, content_type, location_key):
    if not period:
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading humidity chart for location: {location_key}")
    fig = plot_humidity_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-pressure", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_pressure(period, content_type, location_key):
    if not period:
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading pressure chart for location: {location_key}")
    fig = plot_pressure_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-uv", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_uv(period, content_type, location_key):
    if not period:
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading UV chart for location: {location_key}")
    fig = plot_uv_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output("plotly-chart-temp-range", "figure"),
    Input("selected-period", "value"),
    Input("selected-content-type", "value"),
    Input("location-key-store", "data"),
    prevent_initial_call=True
)
def build_plotly_figure_temp_range(period, content_type, location_key):
    if not period or content_type != "daily":
        import plotly.graph_objects as go
        return go.Figure()
    print(f"Loading temp range chart for location: {location_key}")
    fig = plot_temp_range_graph(period, content_type)
    fig.update_layout(template="plotly_white")
    return fig


@callback(
    Output('location-info', 'children'),
    Output('location-info-badge', 'children'),
    Output('api_key', 'placeholder'),
    Output('location-key-store', 'data'),
    Input('selected-grid-store', 'data'),
    Input('selected-period', 'value'),
    Input('selected-content-type', 'value'),
)
def update_location_info(selected_grid, period, content_type):
    #Update location display and API coordinates
    triggered = ctx.triggered_id
    
    # update location if grid changed
    if triggered == 'selected-grid-store':
        lat, lon = terrain_module.terrain.get_location_info(selected_grid)
        
        if selected_grid != 'full_view' and lat and lon:
            print(f"\n{'='*50}\nLOCATION CHANGED TO: {selected_grid}\n{'='*50}")
            api.update_location_from_terrain(lat, lon)
            data_merging.init_daily_fetch()
            print(f"New location key: {api.get_location_key()}\n{'='*50}\n")
    
    # get weather data for current period
    if not period:
        temp, precip, wind = 'N/A', 'N/A', 'N/A'
    else:
        temp, precip, wind = get_weather_data_for_period(period, content_type)
    
    if selected_grid == 'full_view':
        location_display = html.Div([
            html.H4(" Full View", className="font-semibold text-lg mb-2 text-blue-900"),
            html.P("Showing entire terrain region", className="text-gray-600 mb-3 text-sm"),
            create_weather_display(temp, precip, wind)
        ])
        header_badge = html.Div([
            html.Div(" Default Location", className="font-semibold text-gray-700"),
            html.Div("Full terrain view", className="text-sm text-gray-500 mt-1")
        ])
        return location_display, header_badge, "Enter custom API key (optional)", api.get_location_key()
    
    lat, lon = terrain_module.terrain.get_location_info(selected_grid)
    
    if not lat or not lon:
        location_display = html.Div([
            html.H4(f"{selected_grid}", className="font-semibold text-lg mb-2 text-blue-900"),
            html.P("No coordinates available", className="text-red-500"),
        ])
        header_badge = html.Div([
            html.Div(f"{selected_grid}", className="font-semibold text-gray-700"),
            html.Div("No data", className="text-sm text-red-500 mt-1")
        ])
        return location_display, header_badge, "Enter custom API key (optional)", api.get_location_key()
    
    location_display = html.Div([
        html.H4(f" {selected_grid}", className="font-semibold text-lg mb-3 text-blue-900"),
        html.Div([
            html.Div([html.Strong("Latitude: "), html.Span(f"{lat:.6f}°")], className="mb-1 text-sm"),
            html.Div([html.Strong("Longitude: "), html.Span(f"{lon:.6f}°")], className="mb-3 text-sm"),
        ], className="text-gray-700"),
        create_weather_display(temp, precip, wind),
        html.Div([html.Span("✓ Weather data loaded", className="text-green-600 text-xs mt-3 block font-semibold")]),
    ])
    
    header_badge = html.Div([
        html.Div(f" {selected_grid}", className="font-semibold text-gray-700"),
        html.Div(f"Lat: {lat:.4f}° | Lon: {lon:.4f}°", className="text-sm text-gray-500 mt-1")
    ])
    
    return location_display, header_badge, f"Custom API for {selected_grid}", api.get_location_key()


@callback(Output('terrain-3d', 'figure'), Input('selected-grid-store', 'data'))
def update_terrain(selected_grid):
    return terrain_module.create_terrain_figure(terrain_module.terrain, selected_grid)


@callback(
    Output('selected-grid-store', 'data'),
    Output('grid-dropdown', 'value'),
    Input('grid-dropdown', 'value'),
    State('selected-grid-store', 'data'),
    prevent_initial_call=False
)
def update_selection(dropdown_val, current_selection):
    """Update grid selection from dropdown only"""
    if dropdown_val:
        return dropdown_val, dropdown_val
    
    return current_selection if current_selection else 'full_view', dropdown_val


if __name__ == "__main__":
    print("WEATHER DASHBOARD WITH TERRAIN LOCATION SELECTOR")
    print(f"Weather data loaded")
    print(f"Terrain data loaded: {len(terrain_module.terrain.folder_bounds)} locations")
    print("\nStarting server at http://127.0.0.1:8050")
    print("\nHow it works:")
    print("  1. Select a terrain location from dropdown or buttons")
    print("  2. API coordinates update automatically")
    print("  3. Weather data fetches for new location")
    print("  4. Charts refresh with new location data")
    print("="*70 + "\n")
    app.run(debug=True)