import streamlit as st
import altair as alt
import pandas as pd

st.set_page_config(
    page_title="Chicago Rodents in Food Inspections",
    page_icon="🐀",
    layout="wide",
)

inspections_data = 'food_inspections_filtered.csv'
rodent_311_data = '311_rodents.csv'

risk_levels = ['Risk 1 (High)', 'Risk 2 (Medium)', 'Risk 3 (Low)']
results = ['Pass', 'Pass w/ Conditions', 'Fail']
code_names = {'1': 'Person in charge present', '2': 'Food sanitation certificate', 
    '3': 'Employee management', '4': 'Proper use of restriction and exclusion',
    '5': 'Proper omiting/diarrhea response', '6': 'Proper eating, drinking, smoking',
    '7': 'Discharge from eyes, nose or mouth', '8': 'Hands clean & washed',
    '9': 'Bare-hand contact with ready-to-eat food', '10': 'Handwashing sinks supplied & accessible',
    '11': 'Food from approved source', '12': 'Food received at proper temperature',
    '13': 'Food in good condition', '14': 'Required records available',
    '15': 'Food separated & protected', '16': 'Food-contact surfaces cleaned & sanitized',
    '17': 'Returned or unsafe food handled properly', '18': 'Proper cooking time & temperature',
    '19': 'Proper reheating for hot holding', '20': 'Proper cooling time & temperature',
    '21': 'Proper hot holding temperatures', '22': 'Proper cold holding temperatures',
    '23': 'Date marking', '24': 'Time as a public health control',
    '25': 'Raw/undercooked food advisory', '26': 'Pasteurized foods used/no prohibited foods',
    '27': 'Proper food additives', '28': 'Toxic substances addressed properly',
    '29': 'Variance/HACCP compliance', '30': 'Pasteurized eggs used',
    '31': 'Water & ice from approved source', '32': 'Variance for special processing',
    '33': 'Cooling methods & equipment', '34': 'Plant food cooked for hot holding',
    '35': 'Thawing methods', '36': 'Thermometers provided & accurate',
    '37': 'Food labeled; original container', '38': 'Insects, rodents & animals',
    '39': 'Contamination prevented during prep & storage', '40': 'Personal cleanliness',
    '41': 'Wiping cloths used & stored', '42': 'Washing fruits & vegetables',
    '43': 'In-use utensils stored properly', '44': 'Utensils & equipment stored properly',
    '45': 'Single-use items stored & used properly', '46': 'Gloves used properly',
    '47': 'Surfaces cleanable & well designed', '48': 'Warewashing facilities',
    '49': 'Non-food-contact surfaces clean', '50': 'Hot & cold water available',
    '51': 'Plumbing & backflow devices', '52': 'Sewage & waste water disposal',
    '53': 'Maintained toilet facilities', '54': 'Garbage & refuse disposal',
    '55': 'Physical spaces maintained', '56': 'Ventilation & lighting',
    '57': 'Food handler training', '58': 'Allergen training',
    '59': 'Previous priority violation corrected', '60': 'Previous core violation corrected',
    '61': 'Inspection summary displayed', '62': 'Clean indoor air ordinance',
    '63': 'Removal of suspension sign'}


df = pd.read_csv(inspections_data)
df['Inspection Date'] = pd.to_datetime(df['Inspection Date'])
df = df[(df['Risk'].isin(risk_levels))&(df['Results'].isin(results))&(df['Inspection Date'] >= '2018-07-01')].copy()

inspections_by_risk = df.groupby('Risk').size().reset_index(name='Inspections')
df['Violation Codes'] = df['Violation Codes'].fillna('').astype(str).str.findall(r'\d+')
code_rates = df.explode('Violation Codes').dropna(subset=['Violation Codes'])
code_rates = code_rates.drop_duplicates(subset=['Inspection ID', 'Violation Codes'])
code_rates = code_rates.groupby(['Risk', 'Violation Codes']).size().reset_index(name='Citations')
code_rates = code_rates.merge(inspections_by_risk, on='Risk')
code_rates['Percentage'] = code_rates['Citations'] / code_rates['Inspections']
code_rates['Violation'] = code_rates['Violation Codes'] + ' · ' + code_rates['Violation Codes'].map(code_names).fillna('Other')


df['Month'] = df['Inspection Date'].dt.to_period('M').dt.to_timestamp()
df['Has 38'] = df['Violation Codes'].fillna("").apply(lambda codes: '38' in codes)
monthly_38 = df.groupby('Month').agg(Inspections=('Has 38', 'size'), Citations=('Has 38', 'sum')).reset_index()
monthly_38['Percentage'] = monthly_38['Citations'] / monthly_38['Inspections']


rats = pd.read_csv(rodent_311_data)
rats = rats[rats['DUPLICATE'] == False].copy()
rats['CREATED_DATE'] = pd.to_datetime(rats['CREATED_DATE'], format='%m/%d/%Y %I:%M:%S %p')
rats['Month'] = rats['CREATED_DATE'].dt.to_period('M').dt.to_timestamp()
monthly_rats = rats.groupby('Month').size().reset_index(name='Complaints')

monthly_38 = monthly_38[(monthly_38['Month'] >= '2019-03-01') & (monthly_38['Month'] <= '2026-10-01')]
monthly_rats = monthly_rats[(monthly_rats['Month'] >= '2019-03-01') & (monthly_rats['Month'] <= '2026-10-01')]





st.title('The Relentless Rodent Factor in Food Inspections')
st.write("By Chloe Kim")

st.markdown("""The City of Chicago once held the dishonor of being named the "Rattiest City in the United States" for a decade in a row
by [Orkin, a widely-cited pest control company](https://www.orkin.com/press-room/los-angeles-rattiest-city-again-2026), until they were
dethroned for 2025 and 2026. This was not because of improvements, however, as Chicago moved to comfortably sit in second place instead.
This trend is concerningly reflected in the city's food inspections of all of its food-providing facilities.""")

# main viz

st.header('The 10 Most Common Violations Cited for Chicago Food Inspections')
st.write("""Click through different food-providing business levels to see what violations are found most frequently.
Insects, rodents & animals (#38) is highlighted in red.""")

risk_buttons = alt.binding_radio(options=risk_levels, labels=['   High risk   ', '   Medium risk   ', '   Low risk   '], name='Filter for Type of Food-Providing Business:   ')
selection = alt.selection_point(fields=['Risk'], bind=risk_buttons, value=[{'Risk': 'Risk 1 (High)'}])

bars = alt.Chart(code_rates).mark_bar(cornerRadiusEnd=4).encode(
    x=alt.X('Percentage:Q', axis=alt.Axis(title='Percentage of Inspections Citing the Violation', format='%')),
    y=alt.Y('Violation:N', sort='-x', axis=alt.Axis(title=None, labelLimit=320)),
    color=alt.condition(alt.datum['Violation Codes'] == '38', alt.value('red'), alt.value('powderblue')),
    tooltip=[alt.Tooltip('Violation:N'),
             alt.Tooltip('Percentage:Q', title='Share of inspections', format='.1%'),
             alt.Tooltip('Citations:Q', title='Inspections citing it', format=','),
             alt.Tooltip('Inspections:Q', title='Total inspections', format=',')]
)

labels = alt.Chart(code_rates).mark_text(align='left', dx=4, fontSize=12, color='black').encode(
    x=alt.X('Percentage:Q'),
    y=alt.Y('Violation:N', sort='-x'),
    text=alt.Text('Percentage:Q', format='.0%')
)

top_violations = (bars + labels).add_params(
    selection
).transform_filter(
    selection
).transform_window(
    rank='row_number()', sort=[alt.SortField('Percentage', order='descending')]
).transform_filter(
    alt.datum.rank <= 10
).properties(
    width=600, height=380
)

st.altair_chart(top_violations)

st.write("""Businesses that provide food are categorized into "risk levels" for food inspectors to understand how often they need
to be inspected. High risk locations, for example, may handle more raw ingredients. But regardless of risk level, citation #38,
Insects, Rodents, and Animals, is a persistent problem with facilities, affecting around 1 in 5.""")

# contextual viz 1

st.header("Are the food inspections simply a reflection of the city's rodent battle?")

rat_line = alt.Chart(monthly_rats).mark_line(color='powderblue', strokeWidth=2).encode(
    x=alt.X('Month:T', axis=alt.Axis(title=None, format='%Y', tickCount='year')),
    y=alt.Y('Complaints:Q', axis=alt.Axis(title='Rat Complaints to 311')),
    tooltip=[alt.Tooltip('Month:T', format='%B %Y'),
             alt.Tooltip('Complaints:Q', title='Rat Complaints', format=',')]
).properties(
    width=700, height=300, title='Rat Complaints Made to 311 Over Time', padding={'top': 25}
)

inspection_line = alt.Chart(monthly_38).mark_line(color='red').encode(
    x=alt.X('Month:T', axis=alt.Axis(title=None, format='%Y', tickCount='year')),
    y=alt.Y('Percentage:Q', axis=alt.Axis(title='Inspections Citing #38', format='%')),
    tooltip=[alt.Tooltip('Month:T', format='%B %Y'),
             alt.Tooltip('Percentage:Q', title='Share of inspections', format='.1%'),
             alt.Tooltip('Citations:Q', title='Inspections citing #38', format=','),
             alt.Tooltip('Inspections:Q', title='Total inspections', format=',')]
).properties(
    width=700, height=300, title='Share of Food Inspections Citing #38 Over Time', padding={'top': 25}
)

st.altair_chart(rat_line)
st.altair_chart(inspection_line)


st.write("""The first graph above displays the amount of rodent-related calls made to 311, Chicago's non-emergency service line.
When comparing the trend with the trend of #38 violations in food inspections, it's clear there is no strong relation between them.
This highlights how persistent of a problem rodents are for food-providing businesses, especially considering the lack of any
signs that the violation citations are decreasing. This shows that there needs to be efforts made from both the City on its general
management of rodents in Chicago, and from food-providing facilities on a seemingly systematic issue of letting rodents be an unwavering concern.""")


# contextual viz 2

st.header('A Glimpse of Current City Measures')

#st.image(['images/oig-viz.png','images/hpherald-viz.jpg'], width=600)

col1, col2 = st.columns(2)

with col1:
    st.subheader('Routine Park Rodent Baiting from the Bureau of Rodent Control')
    st.image('images/oig-viz.png', width=600)

with col2:
    st.image('images/hpherald-viz.jpg', width=600)


st.write("Visualizations provided by the City of Chicago Office of Inspector General and Hyde Park Herald respectively. Detailed sources can be found below.")

st.write("""The left map marks the routine rodent baiting (a rodent extermination process) provided by the Bureau of Rodent Control in parks.
It is clear it is unreasonably concentrated in the northeast of Chicago and limited in coverage, especially considering that Chicago is home
to a vast number of parks found all throughout the city. This becomes particularly concerning when comparing it to the map on the right, which
shows 311 rodent complaints by Zip Code. Areas with much larger numbers of rodent complaints have no routine park treatments, allowing their rodent
populations to go unchecked. This shows a lack of appropriate drive from the City to address its rodent issue.""")

st.write("""While Chicago's food-providing facilities are responsible for making their own efforts in addressing rodent issues, it can only remain
an uphill battle without the help of the City. With how prevalent rodent concerns are, it is clear that the level of effort for the past seven years has 
been unbelievably insufficient and unacceptable. Chicago citizens have the right to enjoy a cleaner city, and that begins with being able to trust their restaurants and
school cafeterias.""")




st.subheader('Data sources')
st.write("""
- Food Inspections data from City of Chicago Data Portal, found at https://data.cityofchicago.org/Health-Human-Services/Food-Inspections/4ijn-s7e5/about_data
- 311 Service Requests data from City of Chicago Data Portal, queried from https://data.cityofchicago.org/Service-Requests/311-Service-Requests/v6vf-nfxy/about_data
- Hyde Park Herald Article, "Rat complaints are down in Chicago. Some Hyde Park blocks are still overrun." by Max Blaisdell. Found at 
https://www.hpherald.com/evening_digest/rat-complaints-are-down-in-chicago-some-hyde-park-blocks-are-still-overrun/article_c348fff9-e14b-4ba5-8cb3-b3fc926426c2.html
- Audit of the Department of Streets and Sanitation’s Rat Abatement Program by the City of Chicago Office of Inspector General.
Can be found at https://igchicago.org/publications/dss-rat-abatement-audit/
- I created the contextual line graphs from the 311 data and food inspections data cited above. The respective code is included in the page file on GitHub.
""")

st.write("""This site provides applications using data that has been modified for use from its original source, www.cityofchicago.org, 
the official website of the City of Chicago. The City of Chicago makes no claims as to the content, accuracy, timeliness, or 
completeness of any of the data provided at this site.  The data provided at this site is subject to change at any time. 
It is understood that the data provided at this site is being used at one’s own risk.""")
