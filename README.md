# Powering AI Data Centers
<img width="3200" height="2440" alt="experiment2_visual" src="https://github.com/user-attachments/assets/fe9e5086-d90c-462b-81fc-506a9d2205ff" />
<img width="3200" height="2440" alt="experiment1_visual" src="https://github.com/user-attachments/assets/639995d6-4f2b-4182-a649-3a3f89de928c" />

CSCI-B405-FA26 course project.

## Project Overview

How can graph algorithms keep the cost of connecting new AI data centers low while keeping the grid reliable? Our project will model power plants, substations, data centers, and communities as a weighted graph, with edges representing transmission connections and weights representing construction costs. We plan to compare low-cost network designs with designs that preserve connectivity after a single transmission-line failure.

This is a simplified graph model. Connectivity alone does not guarantee that a real electrical grid can meet demand or remain stable; power flow, line capacity, and electrical stability are outside our initial scope.

## Team

| Name | IU Email | IU GitHub Username | Role |
| --- | --- | --- | --- |
| Patrick Taylor | patrtayl@iu.edu | patrtayl | Project Manager (PM): coordinate the team, timeline, and submission |
| Shiva Saravanan | shisara@iu.edu | shisara | Implements Kruskal's/Prim's algorithms |
| Tunak Nayak | tunayak@iu.edu | tunayak | Data Representation and Graphing|
| Luke Sundquist | lsundqui@iu.edu | lsundqui | Implement DFS bridge detection and greedy augmentation for reliability checks |
| Ethan Deatrick:  | ethdeatr@iu.edu | ethdeatr | Testing and evaluation |


## Planned Approach

The following methods are candidates; the team will finalize the scope in the proposal.

- **Minimum spanning tree (MST):** a minimum-cost baseline when all vertices in a connected input graph must be connected. A tree has no redundant paths, so it is vulnerable to edge failures.
- **Shortest paths and Steiner-tree approximation:** explore connecting only selected required locations while allowing intermediate vertices.
- **Reliability augmentation:** add connections to improve resilience, then remove each edge in turn and use graph search to check whether the required locations remain connected.
- **Correctness checks:** compare against brute-force solutions on small graphs and test known examples and edge cases.

We plan to measure total selected-edge cost, algorithm running time, and connectivity after individual edge failures. Comparisons will use the same required locations and input assumptions.

## Planned Data and Inputs

The course project description identifies these starting sources:

- Department of Energy / Lawrence Berkeley National Laboratory transmission-line data: [CSV download](https://data.openei.org/files/8742/ferc_eia_transmission_lines_public.csv).
- [EIA Form 860](https://www.eia.gov/electricity/data/eia860/) for power-plant information.
- U.S. Census Bureau population data: [ACS 2020–2024 5-year estimates, table B01003 (Total Population)](https://data.census.gov/table/ACSDT5Y2024.B01003?g=040XX00US18$1400000) for all census tracts in Indiana. Tract center coordinates come from the [2024 Census Gazetteer tract file for Indiana](https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.2024.html) ([`2024_gaz_tracts_18.txt`](data/2024_gaz_tracts_18.txt)). 
- Data-center locations: [IM3 Open Source Data Center Atlas (v2026.02.09)](https://doi.org/10.57931/3017294) from Pacific Northwest National Laboratory, built from OpenStreetMap and filtered to Indiana ([interactive map](https://immm-sfa.github.io/datacenter-atlas/)). File: [`im3_open_source_data_center_atlas_v2026.02.09.csv`](data/im3_open_source_data_center_atlas_v2026.02.09.csv). 
- Small generated graphs for correctness tests and controlled benchmarks.

**Access and preparation status:** **Access and preparation status:** Complete. All source files are in `data/`. Power plants, communities, and the IU data center become required vertices, and transmission-line endpoints become optional vertices. Existing lines are edges with $0 cost. Candidate new lines link each required location to its 3 nearest endpoints and join the 8 disconnected grid pieces, for 241 candidates in total. Candidate costs assume $1,000,000 per km of straight-line (Haversine) distance. Duplicate lines between the same endpoints are removed.

## Repository Structure

```text
powering-ai-data-centers/
├── README.md          # Project overview, team, and run instructions
├── src/               # Algorithm implementations
├── data/              # Small datasets and scripts to download or generate inputs
├── tests/             # Correctness tests, including brute-force comparisons
├── experiments/       # Benchmark scripts and raw results
└── report/            # Proposal, final report, figures, and meeting log
```

## How to Run

Implementation is in development. Run instructions will be added when executable code is available.

- **Language and version:** Python 3.11
- **Dependencies and installation:** pip install matplotlib pytest pandas
- **Data preparation command:** python src/graph_builder.py
- **Program command:** python experiments/compare_algorithms.py
- **Test command:** python -m pytest tests
- **Benchmark command:** python experiments/reliablity_experiment.py and python experiments/generate_visuals.py

## Team Workflow

- Each member commits from their own IU GitHub account.
- Each member must make at least one commit by **October 28, 2026**.
- Record meeting decisions and assigned tasks in the report folder.

## Starting References

- L. Kou, G. Markowsky, and L. Berman. *A Fast Algorithm for Steiner Trees.* Acta Informatica, 1981.
- K. P. Eswaran and R. E. Tarjan. *Augmentation Problems.* SIAM Journal on Computing, 1976.
- Course project description: **Project 20 — Powering AI Data Centers**.

## Status

Complete. All algorithms (Prim, Kruskal, Dijkstra, Steiner tree, DFS bridge detection, greedy augmentation) are implemented and tested, and both experiments are finished. See Results above.
