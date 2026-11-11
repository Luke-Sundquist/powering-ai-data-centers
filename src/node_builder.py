# Node builder
# Creates the nodes for the network graph
#
# The nodes include:
#   Power plants: Locations of nearby power plants
#
#   Communities: Census tract locations that also
#                include population information
#
#   Data center: The IU data center, the geographic center of the study
#
#   Transmission endpoints: Starting and ending coordinates of existing 
#                           transmission lines.
#
# every node will have:
#   unique ID
#   type (power plant, datacenter, etc.)
#   name
#   coordinates
# community nodes also store an addition population attribute.
import json


# create nodes for power pants, the data center, communities, and endpoints
def build_nodes(nearby_plants, nearby_lines, iu, communities):

    nodes = {}

    # add power plant nodes
    # uses data set plant codes to create each ID to avoid collisions
    # ex: plant code = 990  results in:  ID = "plant_990"
    for _, plant in nearby_plants.iterrows():
        plant_id = f"plant_{int(plant['Plant Code'])}"

        # store plant information in dictionary
        nodes[plant_id] = {
            "type": "power_plant",
            "name": str(plant["Plant Name"]),
            "latitude": float(plant["Latitude"]),
            "longitude": float(plant["Longitude"])
        }

    # add IU data center node
    datacenter_id = f"datacenter_{int(iu['id'])}"
    nodes[datacenter_id] = {
        "type": "data_center",
        "name": str(iu["name"]),
        "latitude": float(iu["lat"]),
        "longitude": float(iu["lon"])
    }


    # add community nodes using census tract data. each community is
    # assigned a unique ID using their GEOID.
    for _, community in communities.iterrows():

        # create community node ID
        community_id = f"community_{community['GEOID']}"

        # add community to dictionary, includes an additional population attribute
        nodes[community_id] = {
            "type": "community",
            "name": str(community["NAME"]),
            "population": int(community["population"]),
            "latitude": float(community["INTPTLAT"]),
            "longitude": float(community["INTPTLONG"])
        }


    # create transmission endpoint nodes
    # each record contains two endpoints stored as geographic coordinates.

    # map coordinates to node IDs to prevent duplicates
    endpoint_lookup = {}
    line_endpoint_ids = {}

    skipped_lines = 0

    # process each transmission line
    for _, line in nearby_lines.iterrows():
        # convert JSON coordinate string into list
        coordinates = json.loads(line["coordinates"])

        # each line should have exactly 2 endpoints
        if len(coordinates) != 2:
            skipped_lines += 1
            continue

        # store node IDs for this line endpoints
        point_ids = []

        for lon, lat in coordinates:
            # round coordinates to six decimals for consistent keys
            coordinate_key = (round(float(lon), 6), round(float(lat), 6))

            # if location not yet encountered, create new node
            if coordinate_key not in endpoint_lookup:
                endpoint_id = (f"endpoint_{len(endpoint_lookup) + 1}")

                # save coordinate node id
                endpoint_lookup[coordinate_key] = endpoint_id

                # add endpoint to node dictionary
                nodes[endpoint_id] = {
                    "type": "transmission_endpoint",
                    "name": endpoint_id,
                    "latitude": coordinate_key[1],
                    "longitude": coordinate_key[0]
                }

            # get node ID for endpoint
            point_ids.append(endpoint_lookup[coordinate_key])

        # avoid creating connection from node to itself
        if point_ids[0] == point_ids[1]:
            skipped_lines += 1
            continue

        # save endpoint IDs, used for building edges
        line_endpoint_ids[int(line["GlobalID"])] = (point_ids[0], point_ids[1])

    return nodes, endpoint_lookup, line_endpoint_ids