import folium.plugins
import geopandas as gpd
import dash
from dash import Dash, html, dcc, Input, Output, callback, dash_table
import pandas as pd
from datetime import date
import folium
import plotly.express as px
from folium.plugins import MarkerCluster, HeatMap
import plotly.graph_objects as go  
import dash_bootstrap_components as dbc 
from flask import send_from_directory

#Load the custom template
with open('2025-219-3-EV-262477/artefact/custom_template.html', 'r') as f:
    custom_template = f.read()


#Start app with my custom html and DONT check callbacks to ensure referenced IDs exist and props are valid
app = Dash(__name__, suppress_callback_exceptions=True, external_stylesheets=[dbc.themes.CYBORG])
app.index_string = custom_template #Overriding dash's silly js and html with my custom more epic html, css and js

#Run  files from the assets folder
@app.server.route('/assets/<path:path>')
def serve_static(path):
    return send_from_directory('assets', path)

# 
app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    html.Div(id='page-content'),
])

#Home Page  empty Layout
home_layout = html.Div([])
#load data after the home page so that it doesnt lag the browser
########################################## LOADING DATA ##########################################

#read data from the csv file 
data = pd.read_csv('2025-219-3-EV-262477/artefact/cleaned_data.csv')
#Mkae geodataframe out of data and create the geomerty column using x and y values from data['Start_Lng'], data['Start_Lat']
data = gpd.GeoDataFrame(data, geometry=gpd.points_from_xy(data['Start_Lng'], data['Start_Lat']))

#Convert time columns to string temporarily and use regex to remove the excess 0s at the end of some times
data['Start_Time'] = data['Start_Time'].str.replace(r'\.\d{6,}$', '', regex=True) 
data['End_Time'] = data['End_Time'].str.replace(r'\.\d{6,}$', '', regex=True)

#Create year column out of the first 4 characters of the Start_Time column
data['year'] = data['Start_Time'].str[:4]

#Convert timestamps to datetime objects
data['Start_Time'] = pd.to_datetime(data['Start_Time'], errors='raise')
data['End_Time'] = pd.to_datetime(data['End_Time'], errors='raise')

#Search for unformatted county names and clean them up
data['County'] = data['County'].str.replace('(City)','')
data['County']=data['County'].str.strip() #make sure theres no trailing white space

#Load US states shapefile into a GeoDataFrame and create a list of state names for our dropdown
states_gdf = gpd.read_file('2025-219-3-EV-262477/artefact/tl_2024_us_state/tl_2024_us_state.shp') #https://www.census.gov/cgi-bin/geo/shapefiles/index.php?year=2024&layergroup=States+%28and+equivalent%29
state_categories = ['All'] + states_gdf['STUSPS'].dropna().unique().tolist()

# Load US counties GeoJSON
#from urllib.request import urlopen
#import json
#with urlopen('https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json') as response:
    #counties = json.load(response)
    #counties_gdf = gpd.GeoDataFrame.from_features(counties['features'])

#county_names = [feature['properties']['NAME'] for feature in counties['features']]
#counties_gdf.drop(inplace = True, columns=['GEO_ID', 'LSAD', 'CENSUSAREA', 'STATE', 'COUNTY'])
# Group data by county and count the number of crashes
#county_crash_counts = data.groupby('County').size().reset_index(name='crash_count')
# Merge the crash counts with the county names
#county_crash_counts = county_crash_counts[county_crash_counts['County'].isin(county_names)]
#unique_counties = data['County'].unique()
# Filter county_names to only include those present in unique_counties
#filtered_county_names = [county for county in county_names if county in unique_counties]
# Update county_names with the filtered list
# Merge the crash counts with the county names
#county_crash_counts = county_crash_counts[county_crash_counts['County'].isin(filtered_county_names)]

# Merge the county crash counts with the county geometries
#merged_data = counties_gdf.merge(county_crash_counts, left_on='NAME', right_on='County', )
#merged_data.drop(axis = 1, inplace = True, columns = ['NAME'])
#county_categories = ['All'] + merged_data['County'].dropna().unique().tolist()

########################################## LOADING DATA ##########################################

#Visualizations Page Layout
visualizations_layout = dbc.Container([
    #Row with columns for table and filtering inputs
    dbc.Row([
        # Column for State Dropdown, Date Calendar, and Severity Slider 
        dbc.Col([
            # State Dropdown
            html.Div([
                html.Label('Select States:', style={'font-weight': 'bold', 'color': '#34495e'}),
                dcc.Dropdown(
                    id='state-dropdown',
                    options=[{'label': state, 'value': state} for state in state_categories], #Dictionary of options different states
                    value=['All'],  #Default value
                    multi=True,
                    searchable=True,         #User Friendly aspects
                    clearable=True,
                    placeholder='Select states...',
                    style={'width': '100%'}  #Make dropdown fill the column width
                ),
            ], style={'margin-bottom': '20px', "margin-top": "20px",}),  

            # Date Calendar
            html.Div([
                html.Label('Select Date Range:', style={'font-weight': 'bold', 'color': '#34495e'}),
                dcc.DatePickerRange(
                    id='my-date-picker-range',
                    min_date_allowed=date(2016, 1, 14),
                    max_date_allowed=date(2023, 3, 31),
                    initial_visible_month=date(2019, 3, 1),
                    end_date=date(2023, 3, 30),
                    calendar_orientation='vertical'
                ),
                html.Div(id='output-container-date-picker-range'),
            ], style={'margin-bottom': '20px'}),  #Add margin so there is space betweeen components

            # Severity Range Slider
            html.Div([
                html.Label('Select Severity Range:', style={'font-weight': 'bold', 'color': '#34495e'}),
                dcc.RangeSlider(
                    min=1, 
                    max=4, 
                    step=1, 
                    value=[1, 4], 
                    id='my-range-slider',
                    marks={i: str(i) for i in range(1, 5)},  #Add marks for each severity level
                    tooltip={"placement": "bottom", "always_visible": True}, 
                ),
                html.Div(id='output-container-range-slider', style={'margin-top': '10px'}),
            ]),
        ], width=4, style= {'background-color': '#d5f5e3', 'border-radius': '10px', 'margin-top': '20px', 'text-color': 'rgb(6, 7, 84)'}),  #Adjusting column width (4 out of 12 for Bootstrap grid)

        #Column for DataTable so users know which code is which state
        dbc.Col([
            html.Div(
                dash_table.DataTable(  
                    id='table',
                    columns=[{"name": col, "id": col} for col in ['STUSPS', 'NAME']],  # nly include STUSPS and name
                    data=states_gdf[['STUSPS', 'NAME']].to_dict('records'),  #Filter data to only include STUSPS and name columns
                    editable=False, #Dont want users to change it
                    style_table={'overflowX': 'auto'},
                    style_header = {'backgroundColor':'rgb(16, 117, 67)','color': 'rgb(6, 7, 84)'}, # Enable horizontal scrolling for the table https://www.google.com/search?client=safari&rls=en&q=rgb+color+picker&ie=UTF-8&oe=UTF-8
                    style_data={'backgroundColor':'rgb(140, 219, 189)','color': 'rgb(6, 7, 84)'}  #https://dash.plotly.com/datatable/style
                ),
                style={
                    'width': '100%',  
                    'height': '400px',  
                    'overflowY': 'auto',  
                    'border': '1px solid #ddd',  
                    'border-radius': '5px',  
                    'padding': '10px'})
        ], width=8),  #width of 8 --> bootstrap css class
    ], style={'margin-bottom': '20px', 'align-items': 'stretch'}),  

    #Charts and insights
    dbc.Row([
        dbc.Col([
            #chloropleth map
            html.Div([
                html.H3('Choropleth Map', style={'color': '#34495e', 'margin-bottom': '10px'}),
                html.Iframe(
                    id='map-iframe-chloro',
                    style={'width': '100%', 'height': '400px', 'border': 'none'}
                ),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px', 'height': '600px',}),
            dbc.Col([
            html.Div([
                html.Label('Insights', style={'font-weight': 'bold', 'color': '#34495e'}),
                html.P(
                    id='Insights', children="The choropleth map shows the distribution of crash severity across different states. States like California and Texas may have higher crash counts due to their large populations and extensive road networks. However, states like Virginia might have a higher proportion of severe crashes (Severity 4), indicating potentially more dangerous driving conditions or road infrastructure issues."
                    "States with higher severity crashes should consider investing in road safety measures, such as better signage, traffic calming measures, and increased law enforcement presence."
                    ),
                html.Div(id='insights-container', style={'margin-top': '10px', 'width': '30%'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#ecf0f1', 'border-radius': '10px',"height": "240px"}),
        ]),
        ]),
        

        dbc.Col([
            html.Div([ #Heat map
                html.H3('Heat Map', style={'color': '#34495e', 'margin-bottom': '10px'}),
                html.Iframe(
                    id='map-iframe-heat',
                    style={'width': '100%', 'height': '650px', 'border': 'none'}
                ),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px', 'height': '600px'}),
            dbc.Col([
            html.Div([
                html.Label('Insights', style={'font-weight': 'bold', 'color': '#34495e'}),
                html.P(
                    id='Insights', children="From the HeatMap, one can see the general distribution of car crashes among different area types. There are less crashes in the countryside than in urban areas, however, of the rural accidents a larger proportion of them are severe."
                    "This supports the consensus that car crashes appear frequently in cities because of narrow streets, traffic congestion etc. Furthermore, it demonstrates the difference in driver behaviour between these regions. Rural areas are usually quieter and people are more likely to drive wrecklessly given this knowledge."
                    "Urban areas could benefit from traffic calming measures, while rural areas might need improved emergency response systems and better road signage."
                ),
                html.Div(id='insights-container', style={'margin-top': '10px', 'width': '30%'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#ecf0f1', 'border-radius': '10px', "height": "240px"}),
        ]),
        ]),
    ]),



    #Bar Chart
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H3('Bar Chart', style={'color': '#34495e', 'margin-bottom': '10px'}),
                dcc.Graph(id='bar', style={'width': '100%', 'height': '400px'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px'}),
            dbc.Col([
            html.Div([
                html.Label('Insights', style={'font-weight': 'bold', 'color': '#34495e'}),
                html.P(
                    id='Insights', children="From the bar chart which depicts each states proportion of crashes we can clearly see that California conatins the most. Interestingly however, they do not house the highest amount of severity 4 crashes."
                    "Virginia contains the most severe crashes despite having a 1/6th of their less severe crashes. "
                ),
                html.Div(id='insights-container', style={'margin-top': '10px', 'width': '30%'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#ecf0f1', 'border-radius': '10px'}),
        ]),
        ]),
    ]),

    # Pie Chart 
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H3('Pie Chart', style={'color': '#34495e', 'margin-bottom': '10px'}),
                dcc.Graph(id='pie', style={'width': '100%', 'height': '400px'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px'}),
        ]),
    ]),
    #Histogram
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H3('Histogram', style={'color': '#34495e', 'margin-bottom': '10px'}),
                dcc.Graph(id='Histogram', style={'width': '100%', 'height': '400px'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px'}),
            dbc.Col([
            html.Div([
                html.Label('Insights', style={'font-weight': 'bold', 'color': '#34495e'}),
                html.P(
                    id='Insights', children="The Histograph indicates that crashes are more frequent during daylight hours, but the severity of crashes tends to increase during nighttime, especially during twilight hours when visibility is reduced."
                    "It serves as no surprise seeing peak accident numbers in times of rush hour traffic. "
                    "Drivers should be extra cautious during twilight hours, and local authorities could improve street lighting in high-risk areas to reduce nighttime crashes."
                ),
                html.Div(id='insights-container', style={'margin-top': '10px', 'width': '30%'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#ecf0f1', 'border-radius': '10px'}),
        ])
        ]),
        
    ]),

    #Map graph
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H3('Map Graph - Based on your input', style={'color': '#34495e', 'margin-bottom': '10px'}),
                html.Iframe(id='map-graph', style={'width': '100%', 'height': '1000px', 'border': 'none'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px'}),
        ]),
    ]),

    # Time Series graph
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H3('Time Series Graph', style={'color': '#34495e', 'margin-bottom': '10px'}),
                dcc.Graph(id='time-series-graph', style={'width': '100%', 'height': '400px'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px'}),
        ]),
        
    ]),

    # scatter fraph
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H3('Scatter Graph', style={'color': '#34495e', 'margin-bottom': '10px'}),
                dcc.Graph(id='scatter-graph', style={'width': '100%', 'height': '600px'}),
            ], style={'margin-bottom': '20px', 'padding': '15px', 'background-color': '#d5f5e3', 'border-radius': '10px'}),
        ]),
    ]),
], fluid=True)  # Use fluid=True for full-width layout


#Callback to switch between pages
@app.callback(
    Output('page-content', 'children'),
    Input('url', 'pathname')
)
def display_page(pathname): #Intelligent way of only running dash layout for the visualizations page, simpler than checking using js 
    if pathname == "/visualizations":
        return visualizations_layout
    elif pathname == "/assets/recommendations.html":
        return html.Iframe(src="/assets/recommendations.html", width="100%", height="1200px")
    else:
        return home_layout

@app.callback(    #Filtering callback --> Gotta be careful with the order of inputs and outputs
    Output('output-container-date-picker-range', 'children'),
    Output('output-container-range-slider', 'children'),
    Output('map-iframe-chloro', 'srcDoc'),
    Output('map-iframe-heat', 'srcDoc'),
    Output('bar', 'figure'),
    Output('pie', 'figure',allow_duplicate = True),
    Input('my-date-picker-range', 'start_date'),
    Input('my-date-picker-range', 'end_date'),
    Input('state-dropdown', 'value'),
    Input('my-range-slider', 'value'),
    prevent_initial_call='initial_duplicate'
)
#callback decorator demands function afterwards
def update_output(start_date, end_date, selected_states, severity): #order of arguments passed matters a lot
    # Filter data by date range
    string_prefix = 'You have selected: '
    if start_date is not None:
        start_date_object = date.fromisoformat(start_date)
        start_date_string = start_date_object.strftime('%B %d, %Y')
        string_prefix += f'Start Date: {start_date_string} | '  #literally adding on the start date to the string prefix
    if end_date is not None:
        end_date_object = date.fromisoformat(end_date)
        end_date_string = end_date_object.strftime('%B %d, %Y')
        string_prefix += f'End Date: {end_date_string}' #literally adding on the end date to the string prefix
    if len(string_prefix) == len('You have selected: '):
        string_prefix = 'Select a date to see it displayed here.'
    if len(selected_states) == 1 and selected_states[0] == 'All':
        selected_states = states_gdf['STUSPS'].dropna().unique().tolist()
    severity_feedback = f"Selected severity range: {severity[0]} to {severity[1]}"

    # Call Graph and map content
   
    map_html_chloro = update_chloro()
    bar_fig = update_bar(selected_states)
    heat_fig = update_heat(selected_states, severity)
    pie = update_pie(selected_states)
    
    return string_prefix, severity_feedback, map_html_chloro, heat_fig, bar_fig, pie #order of return matters a lot
  

def update_chloro():
    #obtain crash counts for individual states
    state_crash_counts = data.groupby('State').size().reset_index(name='crash_count')

    # Merge the crash counts with the state names
    state_crash_counts = state_crash_counts[state_crash_counts['State'].isin(state_categories)] #dont even think i need this but its too late now
    merged_state_data = states_gdf.merge(state_crash_counts, left_on='STUSPS', right_on='State') #merge state geojson with crash counts

    # Create a choropleth map
    fig = px.choropleth_mapbox(
        merged_state_data,
        geojson=states_gdf.set_index('STUSPS')['geometry'],
        locations='STUSPS',
        color='crash_count',
        color_continuous_scale="Viridis",
        mapbox_style="open-street-map",
        zoom=3,
        center={"lat": 37.0902, "lon": -95.7129},
        opacity=0.5,
        labels={'crash_count': 'Number of Crashes'},
        height=390,
        width=690, #by inspecting element i can determine by eye test what my width and height need to be 
        hover_name='NAME'
    )
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})

    return fig.to_html(full_html=False)


def update_heat(selected_states, severity):
    filtered_data = data
    filtered_data = filtered_data[filtered_data['State'].isin(selected_states)] #filtering
    filtered_data = filtered_data[filtered_data['Severity'] == 4]
    heatmap_map = folium.Map(location=[37.0902, -95.7129], zoom_start=5)

    #Extract the latitude and longitude data
    heat_data = [[point.y, point.x] for point in filtered_data['geometry']]

    # Add the heatmap layer
    HeatMap(heat_data).add_to(heatmap_map)
    #folium.plugins.Geocoder().add_to(heatmap_map)
    folium.TileLayer(tiles = 'CartoDB positron', overlay=False).add_to(heatmap_map)
    folium.TileLayer(tiles ='CartoDB dark_matter', overlay=False).add_to(heatmap_map)
    folium.LayerControl().add_to(heatmap_map)

    return heatmap_map._repr_html_()

def update_bar(selected_states): 
    filtered_data = data[data['State'].isin(selected_states)]
    filtered_data = data.groupby(['State', 'Severity']).size().reset_index(name='crash_count') #filtering and sorting
    filtered_data = filtered_data.sort_values(by='crash_count', ascending=False)
# Filter for the highest severity crashes
#highest_severity_data = filtered_data[filtered_data['Severity'] == data['Severity'].max()]
    #filtered_data['Severity'] = filtered_data['Severity'].sort_values(ascending=False)
    filtered_data['Severity'] = filtered_data['Severity'].astype(str)
    #We have to convert to string for discrete colors because we want out severity to be visibly sperated 
    fig = px.bar(
        filtered_data,
        x='State',
        y='crash_count',
        title='States with the Highest Severity Car Crashes',
        labels={'crash_count': 'Number of Crashes'},
        text='crash_count',
        color='Severity',
        barmode='group',
        hover_data=['Severity'],
        height=400,
        
        #color_discrete_sequence=['red', 'orange', 'yellow', 'green', 'blue']
    )
    return fig


def update_pie(selected_states):
    filtered_data = data[data['State'].isin(selected_states)]
    # new df consisting of crash counts for each state
    crash_count = filtered_data.groupby(['year', 'State']).size().reset_index(name='crash_count')
    
    # Calculate the total crashes for each year across all states
    total_crashes_per_year = data.groupby('year').size().reset_index(name='total_crashes')
    
    # Merge the total crashes per year with the crash counts for selected states
    crash_count = crash_count.merge(total_crashes_per_year, on='year', how='left')
    
    # Calculate the percentage of crashes for each state relative to the total crashes for that year
    crash_count['percentage'] = (crash_count['crash_count'] / crash_count['total_crashes']) * 100
    
    # Define a threshold for merging small states into "Other"
    threshold = 1.0  # States with less than 1% of total crashes for the year will be merged into "Other"
    
    # Merge small states into "Other"
    crash_count['State'] = crash_count.apply(
        lambda row: row['State'] if row['percentage'] >= threshold else 'Other', axis=1
    )
    
    # Recalculate crash counts after merging
    crash_count = crash_count.groupby(['year', 'State']).agg({'crash_count': 'sum', 'percentage': 'sum'}).reset_index()
    
    # Get unique years for animation frames
    years = crash_count['year'].unique()
    
    # Create a list of frames for the animation
    frames = []
    for year in years:
        year_data = crash_count[crash_count['year'] == year]
        frame = go.Frame(
            data=[go.Pie(
                labels=year_data['State'],
                values=year_data['crash_count'],
                name=str(year),
                textinfo='percent',  # Show percentages on the pie chart
                hoverinfo='label+percent+value'  # Show label, percentage, and value on hover
            )],
            name=str(year)
        )
        frames.append(frame)
    
    # Display the initial figure with the first year's data
    initial_year = years[0]
    initial_data = crash_count[crash_count['year'] == initial_year]
    
    fig = go.Figure(
        data=[go.Pie(
            labels=initial_data['State'],
            values=initial_data['crash_count'],
            name=str(initial_year),
            textinfo='percent',  # Show percentages on the pie chart
            hoverinfo='label+percent+value'  # Show label, percentage, and value on hover
        )],
        frames=frames
    )
    
    # Add animation controls (Play and Pause buttons)
    fig.update_layout(
        updatemenus=[{
            'type': 'buttons',
            'showactive': True,
            'buttons': [{
                'label': 'Play',
                'method': 'animate',
                'args': [None, {'frame': {'duration': 1000, 'redraw': True}, 'fromcurrent': True}]
            }, {
                'label': 'Pause',
                'method': 'animate',
                'args': [[None], {'frame': {'duration': 0, 'redraw': True}, 'mode': 'immediate'}]
            }]
        }],
        title='Percentage of Car Crashes in Selected States Over Time (Relative to Total Crashes for Each Year)'
    )
    
    # Add a slider to control the animation frames
    fig.update_layout(sliders=[{
        'steps': [{
            'args': [[frame.name], {'frame': {'duration': 0, 'redraw': True}, 'mode': 'immediate'}],
            'label': frame.name,
            'method': 'animate'
        } for frame in frames]
    }])
    
    return fig

@callback( #cllback for updating map based on user clicking on time graphs
    Output('map-graph', 'srcDoc'),
    Output('time-series-graph', 'figure'),
    Output('scatter-graph', 'figure'),
    Output('Histogram', 'figure'),
    Input('state-dropdown', 'value'),
    Input('my-date-picker-range', 'start_date'),
    Input('my-date-picker-range', 'end_date'),
    Input('my-range-slider', 'value'),
    Input('time-series-graph', 'clickData'),
    Input('Histogram', 'clickData'),
    prevent_initial_call='initial_duplicates'
)
def update_graphs(selected_states, start_date, end_date, severity, clickData, select):
    #Moved a lot of filtering into this fuunction to avoid needless repetition
    temp = data.copy()
    stad = states_gdf.copy() #copy just in case it dont work    

    if len(selected_states) == 1 and selected_states[0] == 'All': #If all is in selected sates dropdown then use all states for data selection
        selected_states = states_gdf['STUSPS'].dropna().unique().tolist()
        temp = temp[temp['State'].isin(selected_states)]
        stad = stad[stad['STUSPS'].isin(selected_states)]

    if 'All' not in selected_states and len(selected_states) > 0: #Allows even just one state to be selected
        temp = temp[temp['State'].isin(selected_states)]
        stad = stad[stad['STUSPS'].isin(selected_states)]
    
    if start_date is not None and end_date is not None:
        start_date = pd.to_datetime(start_date)
        end_date = pd.to_datetime(end_date)
        temp = temp[(temp['Start_Time'] >= start_date) & (temp['Start_Time'] <= end_date)]

    if severity is not None:
        temp = temp[(temp['Severity'] >= severity[0]) & (temp['Severity'] <= severity[1])]

    selected_date = None
    if clickData:
        selected_date = clickData['points'][0]['x'] #clcik data corresponds to a point of time on the graph
        temp = temp[temp['Start_Time'].dt.date == pd.to_datetime(selected_date).date()]
    
    map_fig = update_map_graph(selected_states, start_date, end_date, severity, clickData, select, temp, stad)
    histogram_fig = update_histogram(selected_states, start_date, end_date, severity, clickData, select, temp, stad)
    #Generate the time series figure
    time_series_fig = update_time_series(selected_states, start_date, end_date, severity, clickData, select, temp, stad)
    scatter_fig = update_scatter()
    #eturn figures
    return map_fig, time_series_fig, scatter_fig, histogram_fig

def update_time_series(selected_states, start_date, end_date, severity, clickData, select , temp, stad):
    filtered_data = temp.copy()
    #group data by date and count crashes
    filtered_data['date'] = filtered_data['Start_Time'].dt.date
    crash_counts_by_date = filtered_data.groupby('date').size().reset_index(name='crash_count')

    fig = px.bar(
        crash_counts_by_date,
        x='date',
        y='crash_count',
        title='Car Crashes Over Time',
        labels={'crash_count': 'Number of Crashes', 'date': 'Date'},
        text='crash_count',
        height=400
    )
    return fig


def update_map_graph(selected_states, start_date, end_date, severity, clickData, select, temp, stad):
    filtered_data = temp.copy() #Im making copies just in case it somehow breaches the functions local scope
    states = stad.copy()

    selected_hour = None
    if select:
        selected_hour = select['points'][0]['x']
        filtered_data = filtered_data[filtered_data['Start_Time'].dt.hour == int(selected_hour)]

    # Convert datetime columns to string for tooltips
    filtered_data['Start_Time_str'] = filtered_data['Start_Time'].dt.strftime('%Y-%m-%d %H:%M:%S')
    filtered_data['End_Time_str'] = filtered_data['End_Time'].dt.strftime('%Y-%m-%d %H:%M:%S')

    tpe = filtered_data.head(10000).drop(columns=['Start_Time', 'End_Time', 'year'], axis=1)
    m = states.explore(name='boundary', style_kwds={'fill': False}, tiles="OpenStreetMap")

    #cant use geopandas explore with 'Start_Time', 'End_Time', 'year' inside df so i just dropped them, im sure there is a workaround but this just saved time
    tpe = tpe.head(100).explore(
        name = 'data',
        m=m, 
        color='red', 
        tooltip=['Start_Time_str', 'Street','State', 'Description','Severity'], 
        popup=True
    )
    
    folium.TileLayer(tiles = 'CartoDB positron', overlay=False).add_to(m)
    folium.TileLayer(tiles ='CartoDB dark_matter', overlay=False).add_to(m)
    #folium.plugins.Geocoder().add_to(m) #searchbar 
    folium.LayerControl().add_to(m)

    # Return the HTML representation of the map
    return m._repr_html_()
    

def update_histogram(selected_states, start_date, end_date, severity, clickData, select, temp, stad):
    filtered_data = temp.copy()
    
    selected_hour = None
    if select:
        selected_hour = select['points'][0]['x']
        filtered_data = filtered_data[filtered_data['Start_Time'].dt.hour == int(selected_hour)]

    filtered_data['hour'] = filtered_data['Start_Time'].dt.hour
    crash_counts_by_hour = filtered_data.groupby('hour').size().reset_index(name='crash_count')

    fig = px.bar(
        crash_counts_by_hour,
        x='hour',
        y='crash_count',
        title='Car Crashes by Hour of Day',
        labels={'crash_count': 'Number of Crashes', 'hour': 'hour'},
        text='crash_count',
        height=400
    )
    return fig

def update_scatter():
    xval = data['Weather_Condition'].value_counts() #total car crashes by weather condition
    highest_severity_data = data[data['Severity'] == 4] #highest severity car crashes
    weather_severity_counts = highest_severity_data['Weather_Condition'].value_counts().reset_index() # highest sevrity car crashes by weather condition
    weather_severity_counts.columns = ['Weather_Condition', 'count'] 

    #filter weather conditions with over 2000 appearances in the highest severity car crashes
    filtered_weather_conditions = weather_severity_counts[weather_severity_counts['count'] > 2000] 
    #calculate the frequency of highest severity car crashes over total car crashes
    
    filtered_weather_conditions['frequency'] = filtered_weather_conditions['count'] / xval[filtered_weather_conditions['Weather_Condition']].values

    fig = px.scatter(
        filtered_weather_conditions,
        x='Weather_Condition',
        y='frequency',
        title='Frequency of Highest Severity Car Crashes by Weather Condition',
        labels={'frequency': 'Frequency of Highest Severity Crashes'},
        size='count',
        color='frequency',
        height=600,
        color_continuous_scale='Reds', 
        template='plotly_dark'   
    )

    fig.update_layout(xaxis_title='Weather Condition', yaxis_title='Frequency')
    return fig



# Run the app
if __name__ == "__main__":
    app.run_server(debug=True)









