import pandas as pd
from datetime import date


# Load the raw data
data = pd.read_csv('2025-219-3-EV-262477/artefact/US_Accidents_March23.csv')

data.drop(inplace=True,columns=['Timezone'
                   ,'Airport_Code','Weather_Timestamp','Humidity(%)'
                   ,'Pressure(in)','Wind_Direction','Amenity','Bump'
                   ,'Crossing','Give_Way','Junction','No_Exit','Railway'
                   ,'Roundabout','Station','Stop','Traffic_Calming'
                   ,'Traffic_Signal','Turning_Loop','Sunrise_Sunset',
                   'Civil_Twilight','Nautical_Twilight','Astronomical_Twilight'])
print('mission success')

data.to_csv('artefact/cleaned_data.csv', index=False, date_format='%Y-%m-%d %H:%M:%S')