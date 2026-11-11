# Data loader
#
# Loads and filters the datasets used to build
# our regional electrical network graph.
#
# Data includes transmission lines, power plants,
# data centers, and Census info.
#
# narrows focus to bloomington indiana area

import json
import pandas as pd
from graph_utils import distance_km

def load_study_data(DATA_DIR, radius_km):
    # get transmission lines
    lines = pd.read_csv(
        DATA_DIR / "ferc_eia_transmission_lines_public.csv",
        low_memory=False
    )

    # get power plants
    plants = pd.read_excel(
        DATA_DIR / "2___Plant_Y2025.xlsx",
        sheet_name="Plant",
        skiprows=1
    )

    # get data centers
    data_centers = pd.read_csv(DATA_DIR / "im3_open_source_data_center_atlas_v2026.02.09.csv")

    # filter to only use indiana
    indiana_lines = lines[lines["state"] == "IN"].copy()
    indiana_plants = plants[plants["State"] == "IN"].copy()
    indiana_centers = data_centers[
        data_centers["state_abb"] == "IN"
    ].copy()

    # narrow focus to bloomington indiana
    # use 75 km radius around IU data center
    # use coordinates to determine which locations are within acceptable radius
    # fidn location of IU data center
    iu = indiana_centers[indiana_centers["name"] == "IU Data Center"].iloc[0]

    # IU data center coords
    center_lat = float(iu["lat"])
    center_lon = float(iu["lon"])

    # create a copy of dataframe
    nearby_plants = indiana_plants.copy()

    # convert lat and lon columns to numeric values to handle missing values
    # convert invalid values to NaN
    nearby_plants["Latitude"] = pd.to_numeric(nearby_plants["Latitude"], errors="coerce")
    nearby_plants["Longitude"] = pd.to_numeric(nearby_plants["Longitude"], errors="coerce")

    # remove plants without valid coordinates
    nearby_plants = nearby_plants.dropna(subset=["Latitude", "Longitude"]).copy()

    # create new column containing each plants distance from the data center
    nearby_plants["distance_km"] = nearby_plants.apply(
        lambda row: distance_km(
            center_lat,
            center_lon,
            float(row["Latitude"]),
            float(row["Longitude"])
        ),
        axis=1
    )

    # keep only power plants within selected radius
    nearby_plants = nearby_plants[nearby_plants["distance_km"] <= radius_km].copy()

    # filter transmission lines by distance
    # each line connects two endpoints, ex: [[long, lat], [long, lat]]
    # if at least one endpoint within desired radius, include line
    def nearest_endpoint_distance(coord_text):
        # convert coordinate string into list
        endpoints = json.loads(coord_text)

        # calculate both endpoint distance from datacenter
        # return distance of closest endpoitn
        return min(
            distance_km(center_lat, center_lon, lat, lon)
            # data stores lon before lat
            for lon, lat in endpoints
        )

    nearby_lines = indiana_lines.copy()

    # add column storing the closest endpoints distance from datacenter
    nearby_lines["distance_km"] = nearby_lines["coordinates"].apply(nearest_endpoint_distance)

    # keep lines with at least one endpoint within desired radius
    nearby_lines = nearby_lines[nearby_lines["distance_km"] <= radius_km].copy()

    return nearby_plants, nearby_lines, iu, center_lat, center_lon



# load and filter census communities
def load_communities(DATA_DIR, center_lat, center_lon, radius_km):

    # create community nodes using US census data
    # each tract will represent one community node
    # two files:
        # ACS population data: contains population estimates for each tract
        # Census Gazetteer data: contains coordinates for each tract
    # use GEOID from both datasets to join population and location data

    # load and process census data
    populations = pd.read_csv(DATA_DIR / "ACSDT5Y2024.B01003-Data.csv", dtype={"GEO_ID": str})
    # keep only rows representing census tracts
    populations = populations[populations["GEO_ID"].str.startswith("1400000US", na=False)].copy()
    # remove the prefix from GEO_ID so we can match with other files GEOID column
    populations["GEOID"] = populations["GEO_ID"].str.removeprefix("1400000US")
    # B01003_001E contains population for each tract, convert these to numbers
    populations["population"] = pd.to_numeric(populations["B01003_001E"], errors="coerce")

    # load cenus tract geographic data
    # GEOID: unique identifier
    # INTPTLAT: latitude of tract
    # INTPTLONG:  longitutde tract
    tracts = pd.read_csv(DATA_DIR / "2024_gaz_tracts_18.txt", sep="\t", dtype={"GEOID": str})

    # remove extra space
    tracts.columns = tracts.columns.str.strip()

    # convert latitude and longitude into numbers.
    # convert missing or invalid values to NaN
    for column in ["INTPTLAT", "INTPTLONG"]:tracts[column] = pd.to_numeric(tracts[column], errors="coerce")

    # both datasets have a GEOID column, which is used to join
    # the population data with the coordinates
    communities = populations.merge(
        tracts[["GEOID", "INTPTLAT", "INTPTLONG"]],
        on="GEOID",
        how="inner",
        validate="one_to_one"
    )

    # select communities with code 18105 (Monroe County)
    communities = communities[communities["GEOID"].str.startswith("18105")].copy()

    # remove communities with missing values or 0 population
    communities = communities.dropna(subset=["population", "INTPTLAT", "INTPTLONG"]).copy()
    communities = communities[communities["population"] > 0].copy()

    # filter communities by distance so they fall withim our study area
    communities["distance_km"] = communities.apply(lambda row: distance_km(
            center_lat, center_lon, row["INTPTLAT"], row["INTPTLONG"]),axis=1)
    communities = communities[communities["distance_km"] <= radius_km].copy()

    return communities