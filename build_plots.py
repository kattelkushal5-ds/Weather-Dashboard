import plotly.express as px
import plotly.graph_objects as go
import polars as pl
import data_merging
import pandas as pd
from datetime import date, time, datetime

# Function to get fresh data
def get_data(data_type):

    #Get fresh data each time
    #0 for hourly, 1 for daily
    return data_merging.open_collected_data(data_type)


def filter_data(df, period, content_type):
    #Helper function to filter data based on period and content type
    if content_type == "daily":
        start_str, end_str = period.split("/")
        start = pd.to_datetime(start_str)
        end = pd.to_datetime(end_str)
        mask = (df["timeastimestamp"] >= start) & (df["timeastimestamp"] <= end)
    else:  # hourly
        d = datetime.strptime(period, "%Y-%m-%d").date()
        start_dt = datetime.combine(d, time(0, 0))
        end_dt = datetime.combine(d, time(23, 0))
        mask = (df["timeastimestamp"] >= start_dt) & (df["timeastimestamp"] <= end_dt)
    
    return df[mask]


def plot_temp_graph(period: str, content_type: str):
    df_data = get_data(1 if content_type == "daily" else 0)
    df_filtered = filter_data(df_data, period, content_type)
    
    if content_type == "daily":
        fig = px.line(
            df_filtered,
            x="time",
            y=["temperature_mean", "felttemperature_mean"],
            labels={"time": "Time", "value": "Temperature (°C)", "variable": "Type"},
        )
        fig.update_traces(line=dict(width=3))
    else:
        fig = px.line(
            df_filtered,
            x="time",
            y=["temperature", "felttemperature"],
            labels={"time": "Time", "value": "Temperature (°C)", "variable": "Type"},
        )
        fig.update_traces(line=dict(width=2))
    
    fig.update_layout(height=300, margin=dict(t=20, b=40, l=40, r=20), showlegend=True)
    return fig


def plot_rain_graph(period: str, content_type: str):
    df_data = get_data(1 if content_type == "daily" else 0)
    df_filtered = filter_data(df_data, period, content_type)
    
    df_filtered["snow"] = df_filtered["snowfraction"] * df_filtered["precipitation"] * 7
    df_filtered["rain"] = df_filtered["precipitation"] - df_filtered["snowfraction"] * df_filtered["precipitation"]
    
    fig = px.bar(
        df_filtered,
        x="time",
        y=["rain", "snow"],
        labels={"time": "Time", "value": "Amount (mm)", "variable": "Type"},
        color_discrete_map={"rain": "#3b82f6", "snow": "#e0f2fe"}
    )
    
    fig.update_layout(height=300, margin=dict(t=20, b=40, l=40, r=20), showlegend=True)
    return fig


def plot_wind_graph(period: str, content_type: str):
    df_data = get_data(1 if content_type == "daily" else 0)
    df_filtered = filter_data(df_data, period, content_type)
    
    if content_type == "daily":
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_filtered["time"],
            y=df_filtered["windspeed_mean"],
            mode='lines',
            name='Mean Wind Speed',
            line=dict(color='#3b82f6', width=3),
            fill='tozeroy',
            fillcolor='rgba(59, 130, 246, 0.2)'
        ))
        fig.add_trace(go.Scatter(
            x=df_filtered["time"],
            y=df_filtered["windspeed_max"],
            mode='lines',
            name='Max Wind Speed',
            line=dict(color='#ef4444', width=2, dash='dot')
        ))
        fig.update_layout(
            xaxis_title="Time",
            yaxis_title="Wind Speed (km/h)",
            height=300,
            margin=dict(t=20, b=40, l=40, r=20),
            hovermode='x unified',
            showlegend=True
        )
    else:
        fig = px.line(
            df_filtered,
            x="time",
            y="windspeed",
            labels={"time": "Time", "windspeed": "Wind Speed (km/h)"},
        )
        fig.update_traces(line=dict(color='#3b82f6', width=2), fill='tozeroy', fillcolor='rgba(59, 130, 246, 0.2)')
        fig.update_layout(height=300, margin=dict(t=20, b=40, l=40, r=20), showlegend=False)
    
    return fig


def plot_humidity_graph(period: str, content_type: str):
    df_data = get_data(1 if content_type == "daily" else 0)
    df_filtered = filter_data(df_data, period, content_type)
    
    if content_type == "daily":
        y_col = "relativehumidity_mean"
    else:
        y_col = "relativehumidity"
    
    fig = px.area(
        df_filtered,
        x="time",
        y=y_col,
        labels={"time": "Time", y_col: "Humidity (%)"},
    )
    fig.update_traces(line=dict(color='#10b981', width=2), fillcolor='rgba(16, 185, 129, 0.3)')
    fig.update_yaxes(range=[0, 100])
    fig.update_layout(height=300, margin=dict(t=20, b=40, l=40, r=20), showlegend=False)
    
    return fig


def plot_pressure_graph(period: str, content_type: str):
    df_data = get_data(1 if content_type == "daily" else 0)
    df_filtered = filter_data(df_data, period, content_type)
    
    if content_type == "daily":
        y_col = "sealevelpressure_mean"
    else:
        y_col = "sealevelpressure"
    
    fig = px.line(
        df_filtered,
        x="time",
        y=y_col,
        labels={"time": "Time", y_col: "Pressure (hPa)"},
    )
    fig.update_traces(line=dict(color='#8b5cf6', width=2.5))
    fig.update_layout(height=300, margin=dict(t=20, b=40, l=40, r=20), showlegend=False)
    
    return fig


def plot_uv_graph(period: str, content_type: str):
    df_data = get_data(1 if content_type == "daily" else 0)
    df_filtered = filter_data(df_data, period, content_type)
    
    # UV Index color mapping
    def get_uv_color(uv):
        if uv <= 2:
            return '#22c55e'  # Green (Low)
        elif uv <= 5:
            return '#eab308'  # Yellow (Moderate)
        elif uv <= 7:
            return '#f97316'  # Orange (High)
        elif uv <= 10:
            return '#ef4444'  # Red (Very High)
        else:
            return '#9333ea'  # Purple (Extreme)
    
    colors = [get_uv_color(uv) for uv in df_filtered["uvindex"]]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df_filtered["time"],
        y=df_filtered["uvindex"],
        marker_color=colors,
        name='UV Index',
        hovertemplate='Time: %{x}<br>UV Index: %{y}<extra></extra>'
    ))
    
    fig.update_layout(
        xaxis_title="Time",
        yaxis_title="UV Index",
        height=300,
        margin=dict(t=20, b=40, l=40, r=20),
        showlegend=False
    )
    
    return fig


def plot_temp_range_graph(period: str, content_type: str):
    """Temperature range visualization (daily only)"""
    if content_type != "daily":
        return go.Figure()
    
    df_data = get_data(1)
    df_filtered = filter_data(df_data, period, content_type)
    
    fig = go.Figure()
    
    # Add range area
    fig.add_trace(go.Scatter(
        x=df_filtered["time"],
        y=df_filtered["temperature_max"],
        mode='lines',
        name='Max Temperature',
        line=dict(color='rgba(239, 68, 68, 0.3)', width=0),
        showlegend=True,
        hovertemplate='Max: %{y:.1f}°C<extra></extra>'
    ))
    
    fig.add_trace(go.Scatter(
        x=df_filtered["time"],
        y=df_filtered["temperature_min"],
        mode='lines',
        name='Min Temperature',
        line=dict(color='rgba(59, 130, 246, 0.3)', width=0),
        fill='tonexty',
        fillcolor='rgba(156, 163, 175, 0.3)',
        showlegend=True,
        hovertemplate='Min: %{y:.1f}°C<extra></extra>'
    ))
    
    # Add mean line
    fig.add_trace(go.Scatter(
        x=df_filtered["time"],
        y=df_filtered["temperature_mean"],
        mode='lines+markers',
        name='Mean Temperature',
        line=dict(color='#f59e0b', width=3),
        marker=dict(size=6),
        hovertemplate='Mean: %{y:.1f}°C<extra></extra>'
    ))
    
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Temperature (°C)",
        height=300,
        margin=dict(t=20, b=40, l=40, r=20),
        hovermode='x unified',
        showlegend=True
    )
    
    return fig