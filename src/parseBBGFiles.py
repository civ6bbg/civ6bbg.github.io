from bs4 import BeautifulSoup
import sqlite3
import numpy as np
import csv
import os

bbg_versions = [None, '7.5', '7.4', '7.3', '7.2', '7.1', '6.5', '6.4', '6.3', '6.2', '6.1', '6.0', '5.8', '5.7', '5.6']

def add_xml_file_to_locs(locs, xml_file, lang):
    if not os.path.exists(xml_file):
        return
    with open(xml_file, "r") as f:
        data = f.read()

    Bs_data = BeautifulSoup(data, "xml")

    b_unique = Bs_data.find_all("Replace")
    for x in b_unique:
        if "Language" in x and x["Language"].lower() != lang.lower():
            print(f"Language mismatch in xml file: {xml_file}!! Expected {lang}, found {x['Language']}")
            continue
        if hasattr(x, "Text") and hasattr(x.Text, "contents"):
            if len(x.Text.contents) > 0:
                locs[x["Tag"]] = x.Text.contents[0]
        elif hasattr(x, "text") and hasattr(x.text, "contents"):
            if len(x.text.contents) > 0:
                locs[x["Tag"]] = x.text.contents[0]
        else:
            print(f"unsual element in xml file: {xml_file}!!")
            print(x)

    Bs_data = BeautifulSoup(data, "xml")

    b_unique = Bs_data.find_all("Row")
    for x in b_unique:
        if hasattr(x, "Text") and hasattr(x.Text, "contents"):
            if len(x.Text.contents) > 0:
                locs[x["Tag"]] = x.Text.contents[0]
        elif hasattr(x, "text") and hasattr(x.text, "contents"):
            if len(x.text.contents) > 0:
                locs[x["Tag"]] = x.text.contents[0]
        else:
            print(f"unsual element in xml file:{xml_file}!!")
            print(x)

def get_locs_data(bbg_version, lang):
    locs = dict()
    db_path = "sqlFiles/DebugLocalization.sqlite"
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(f"SELECT * FROM LocalizedText WHERE Language = '{lang}'")
    rows = crsr.fetchall()

    for r in rows:
        locs[r[1]] = r[2]

    add_xml_file_to_locs(locs, f'sqlFiles/expandedBase_{lang}.xml', lang)

    add_xml_file_to_locs(locs, f'lang/steelThunder/MoarUniqueUnits_LocalisationText_{lang}.xml', lang)

    connection.close()

    db_path = "sqlFiles/CivVILocalization.sqlite"
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(f"SELECT * FROM LocalizedText_{lang}")
    rows = crsr.fetchall()

    for r in rows:
        locs[r[1]] = r[2]

    connection.close()

    add_xml_file_to_locs(locs, f"lang/general/{lang}.xml", lang)
    if bbg_version == None:
        return locs

    # Reading BBM XML files
    add_xml_file_to_locs(locs, f"bbm_xml/{lang}.xml", lang)

    add_xml_file_to_locs(locs, f"bbg_xml/{bbg_version}/{lang}.xml", lang)

    for bbg_ver in reversed(bbg_versions):
        add_xml_file_to_locs(locs, f"lang/{bbg_ver}/{lang}.xml", lang)
        if bbg_ver == bbg_version:
            break

    return locs

locs_data_cache = {}

def get_locs_data_with_fallback(bbg_version, lang):
    if (bbg_version, lang) in locs_data_cache:
        return locs_data_cache[(bbg_version, lang)]
    locs = get_locs_data(bbg_version, lang)
    if lang != 'en_US':
        en_US_locs = get_locs_data(bbg_version, 'en_US')
        for k in en_US_locs:
            if k not in locs:
                locs[k] = en_US_locs[k]
    locs_data_cache[(bbg_version, lang)] = locs
    return locs

def get_civ_name(name):
    if name == 'CIVILIZATION_LIME_TEOTIHUACAN':
        return 'CIVILIZATION_TEOTIHUACAN'
    elif name == 'CIVILIZATION_LIME_THULE':
        return 'CIVILIZATION_THULE'
    elif name == 'CIVILIZATION_SUK_SWAHILI':
        return 'CIVILIZATION_SWAHILI'
    elif name == 'CIVILIZATION_SUK_TIBET':
        return 'CIVILIZATION_TIBET'
    else:
        return name

def get_civs_tables(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(
        """SELECT CivilizationType, LeaderType, CivilizationName, CivilizationAbilityName, CivilizationAbilityDescription, LeaderName, LeaderAbilityName, LeaderAbilityDescription
           FROM Players WHERE Domain = 'Players:Expansion2_Players'"""
    )
    rows = crsr.fetchall()

    rows = sorted(rows, key=lambda civ: get_civ_name(civ[0]))
    civLeaders = []
    civLeaderItems = dict()
    uniques = []

    for val in rows:
        if val[0] + val[1] not in uniques:
            civLeaders.append(val)
            uniques.append(val[0] + val[1])

    for row in civLeaders:
        crsr.execute(f"SELECT * FROM PlayerItems WHERE CivilizationType = '{row[0]}' AND LeaderType = '{row[1]}' AND Domain = 'Players:Expansion2_Players'")
        items = crsr.fetchall()
        unique_items = []
        unique_items_names = []
        for val in items:
            if val[3] not in unique_items_names:
                unique_items.append(val)
                unique_items_names.append(val[3])
        civLeaderItems[row] = unique_items

    connection.close()
    return civLeaderItems

def get_expanded_civs_tables(db_path):
    connection = sqlite3.connect(db_path)

    expanded_bbg_leaders = [
        'LEADER_CVS_ANACAONA',
        'LEADER_JFD_STANISLAW',
        'LEADER_MER_MARIA_THERESA',
        'LEADER_MER_THEODORIC',
        'LEADER_SUK_VERCINGETORIX_DLC',
        'LEADER_JFD_OLYMPIAS',
        'LEADER_LL_TEKINICH_II',
        'LEADER_LIME_PHOE_AHIRAM',
        'LEADER_SUK_AL_HASAN',
        'LEADER_LIME_TEO_OWL',
        'LEADER_LIME_THULE_DAVE',
        'LEADER_SUK_TRISONG_DETSEN'
    ]
    expanded_bbg_condition = " OR ".join([f"LeaderType = '{leader}'" for leader in expanded_bbg_leaders])
    crsr = connection.cursor()
    crsr.execute(
        f"""SELECT CivilizationType, LeaderType, CivilizationName, CivilizationAbilityName, CivilizationAbilityDescription, LeaderName, LeaderAbilityName, LeaderAbilityDescription
         FROM Players WHERE Domain = 'Players:Expansion2_Players'
         AND ({expanded_bbg_condition})
         """
    )
    unsorted_rows = crsr.fetchall()

    rows = []
    for l in expanded_bbg_leaders:
        for r in unsorted_rows:
            if r[1] == l:
                rows.append(r)
                break
    civLeaders = []
    civLeaderItems = dict()
    uniques = []

    for val in rows:
        if val[0] + val[1] not in uniques:
            civLeaders.append(val)
            uniques.append(val[0] + val[1])

    for row in civLeaders:
        crsr.execute(f"SELECT * FROM PlayerItems WHERE CivilizationType = '{row[0]}' AND LeaderType = '{row[1]}' AND Domain = 'Players:Expansion2_Players'")
        items = crsr.fetchall()
        unique_items = []
        unique_items_names = []
        for val in items:
            if val[3] not in unique_items_names:
                unique_items.append(val)
                unique_items_names.append(val[3])
        civLeaderItems[row] = unique_items

    connection.close()
    return civLeaderItems


def get_units_dict(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM Units")
    rows = crsr.fetchall()
    for r in rows:
        res[r[0]] = r
    connection.close()
    return res


def get_tech_to_loc_dict(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM Technologies")
    rows = crsr.fetchall()
    for r in rows:
        res[r[0]] = r[1]
    connection.close()
    return res


def get_civic_to_loc_dict(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM Civics")
    rows = crsr.fetchall()
    for r in rows:
        res[r[0]] = r[1]
    connection.close()
    return res


def get_city_states(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM CityStates WHERE Domain = 'Expansion2CityStates' ORDER BY CityStateCategory, CivilizationType")
    rows = crsr.fetchall()

    cityStates = []
    uniques = []

    for val in rows:
        if val[0] + val[1] not in uniques:
            cityStates.append(val)
            uniques.append(val[0] + val[1])

    connection.close()
    return cityStates


def get_beliefs(db_path, belief_type):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(f"SELECT * FROM Beliefs WHERE BeliefClassType = '{belief_type}'")
    rows = crsr.fetchall()
    connection.close()
    return rows


def get_governors_list(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT GovernorType, Name, Description, Title, ShortTitle, TransitionStrength, AssignCityState FROM Governors")
    rows = crsr.fetchall()
    connection.close()
    return rows

def get_expanded_governors_list(db_path):
    connection = sqlite3.connect(db_path)

    expanded_bbg_governors = [
        'GOVERNOR_LIME_TEO_OWL_EMISSARY'
    ]
    expanded_bbg_condition = " OR ".join([f"GovernorType = '{leader}'" for leader in expanded_bbg_governors])

    crsr = connection.cursor()
    crsr.execute(f"SELECT GovernorType, Name, Description, Title, ShortTitle, TransitionStrength, AssignCityState FROM Governors WHERE {expanded_bbg_condition}")
    rows = crsr.fetchall()
    connection.close()
    return rows


def get_governors_promotion_sets_dict(db_path, governor_list, governor_promotion_dict):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    for gov in governor_list:
        crsr.execute(f"SELECT * FROM GovernorPromotionSets WHERE GovernorType='{gov[0]}'")
        rows = crsr.fetchall()
        sorted_rows = sorted(
            rows,
            key=lambda x: (
                governor_promotion_dict[x[1]][3],
                governor_promotion_dict[x[1]][4],
            ),
        )
        sorted_rows = [governor_promotion_dict[i[1]] for i in sorted_rows]
        res[gov[0]] = {}
        for i in np.arange(4):
            res[gov[0]][i] = {}
        for item in sorted_rows:
            res[gov[0]][item[3]][item[4]] = item
    connection.close()
    return res


def get_governors_promotion_dict(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM GovernorPromotions")
    rows = crsr.fetchall()
    promotion_to_row = {}
    for r in rows:
        promotion_to_row[r[0]] = r
    connection.close()
    return promotion_to_row


def get_natural_wonders_list(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT FeatureType, Name, Description FROM NaturalWonders WHERE Domain = 'Expansion2NaturalWonders'")
    rows = crsr.fetchall()
    connection.close()
    return rows


def get_world_wonders_list(db_path, only_expanded_bbg = False):
    connection = sqlite3.connect(db_path)

    bbg_expanded_world_wonders = []
    bbg_expanded_world_wonders = [
        'WON_CL_BUILDING_ARECIBO',
        'BUILDING_PORCELAIN_TOWER'
    ]
    bbg_expanded_world_wonders_condition = " OR ".join([f"BuildingType = '{wonder}'" for wonder in bbg_expanded_world_wonders])
    crsr = connection.cursor()
    query = f'''SELECT
            b.BuildingType,
            b.Name,
            b.Cost,
            b.PrereqDistrict,
            ds.Name,
            b.Description,
            b.Housing,
            b.Entertainment,
            b.Maintenance,
            b.CitizenSlots,
            byc.YieldType,
            byc.YieldChange,
            bcyc.YieldType,
	        bcyc.YieldChange,
         	gpc.Name,
	        bgpp.PointsPerTurn,
         	bgw.GreatWorkSlotType,
	        bgw.NumSlots,
         	bydc.OldYieldType,
	        bydc.NewYieldType,
         	bycbwp.YieldType,
	        bycbwp.YieldChange,
         	bxp2.EntertainmentBonusWithPower,
            b.PrereqTech,
            b.PrereqCivic
        FROM BUILDINGS b
        LEFT JOIN Building_YieldChanges byc Using(BuildingType)
        LEFT JOIN Building_CitizenYieldChanges bcyc Using(BuildingType)
        LEFT JOIN Building_GreatPersonPoints bgpp Using(BuildingType)
        LEFT JOIN GreatPersonClasses gpc Using(GreatPersonClassType)
        LEFT JOIN Building_GreatWorks bgw Using(BuildingType)
        LEFT JOIN Building_YieldDistrictCopies bydc Using(BuildingType)
        LEFT JOIN Building_YieldChangesBonusWithPower bycbwp Using(BuildingType)
        LEFT JOIN Buildings_XP2 bxp2 Using(BuildingType)
        LEFT JOIN Districts ds On b.PrereqDistrict = ds.DistrictType
        WHERE b.IsWonder = 1 {f"AND ({bbg_expanded_world_wonders_condition})" if only_expanded_bbg else ""}
        Order BY b.Name
    '''
    crsr.execute(query)
    wonder_rows = crsr.fetchall()
    crsr.execute("SELECT TechnologyType, EraType FROM Technologies")
    tech_rows = crsr.fetchall()
    tech_to_era_dict = {}
    for tech in tech_rows:
        tech_to_era_dict[tech[0]] = tech[1]
    crsr.execute("SELECT CivicType, EraType FROM Civics")
    civic_rows = crsr.fetchall()
    civic_to_era_dict = {}
    for civic in civic_rows:
        civic_to_era_dict[civic[0]] = civic[1]

    eras = [
        "ERA_ANCIENT",
        "ERA_CLASSICAL",
        "ERA_MEDIEVAL",
        "ERA_RENAISSANCE",
        "ERA_INDUSTRIAL",
        "ERA_MODERN",
        "ERA_ATOMIC",
    ]
    era_to_loc = lambda x: f"LOC_{x}_NAME"
    result = {era_to_loc(era): {} for era in eras}

    for wonder in wonder_rows:
        wonder_tech = wonder[23]
        wonder_civic = wonder[24]
        wonder_tech_civic_era = None
        if wonder_tech is not None:
            wonder_tech_civic_era = era_to_loc(tech_to_era_dict[wonder_tech])
        elif wonder_civic is not None:
            wonder_tech_civic_era = era_to_loc(civic_to_era_dict[wonder_civic])
        else:
            print(f"Wonder {wonder[0]} has no tech or civic prerequisites!")
            continue
        if wonder[0] not in result[wonder_tech_civic_era]:
            result[wonder_tech_civic_era][wonder[0]] = []
        result[wonder_tech_civic_era][wonder[0]].append(wonder)
    connection.close()
    return result


def get_dark_age_card_list(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM Policies WHERE PrereqCivic is NULL AND RequiresGovernmentUnlock is NULL")
    rows = crsr.fetchall()
    connection.close()
    return rows


def get_eras_name_dict(eras, db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT EraType, Name FROM Eras")
    rows = crsr.fetchall()
    connection.close()

    eras_translation = {}
    for row in rows:
        if row[0] in eras:
            eras_translation[row[0]] = row[1]

    return eras_translation


def get_dark_age_card_list_eras(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM Policies_XP1")
    rows = crsr.fetchall()
    connection.close()

    eras = [
        "ERA_CLASSICAL",
        "ERA_MEDIEVAL",
        "ERA_RENAISSANCE",
        "ERA_INDUSTRIAL",
        "ERA_MODERN",
        "ERA_ATOMIC",
        "ERA_INFORMATION",
        "ERA_FUTURE",
    ]
    card_to_era_dict = {}
    for i in range(len(rows)):
        start = False
        end = False
        for j in range(len(eras)):
            if rows[i][1] == eras[j]:
                start = True
                card_to_era_dict[rows[i][0]] = []
            if start and not end:
                card_to_era_dict[rows[i][0]].append(eras[j])
            if rows[i][2] == eras[j]:
                end = True
                break
    return card_to_era_dict


def get_dark_age_card_list_per_era(dark_age_policy, dark_age_policy_era):
    eras = [
        "ERA_CLASSICAL",
        "ERA_MEDIEVAL",
        "ERA_RENAISSANCE",
        "ERA_INDUSTRIAL",
        "ERA_MODERN",
        "ERA_ATOMIC",
        "ERA_INFORMATION",
        "ERA_FUTURE",
    ]
    era_to_card_dict = {era: [] for era in eras}
    for card in dark_age_policy:
        for era in dark_age_policy_era[card[0]]:
            era_to_card_dict[era].append(card)
    return era_to_card_dict


def get_dedication_list_per_era(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT * FROM CommemorationTypes")
    rows = crsr.fetchall()
    connection.close()

    eras = [
        "ERA_CLASSICAL",
        "ERA_MEDIEVAL",
        "ERA_RENAISSANCE",
        "ERA_INDUSTRIAL",
        "ERA_MODERN",
        "ERA_ATOMIC",
        "ERA_INFORMATION",
        "ERA_FUTURE",
    ]
    eras_name = get_eras_name_dict(eras, db_path)

    era_to_dedication_dict = {era: [] for era in eras_name.values()}
    for i in range(len(rows)):
        start = rows[i][5]
        end = rows[i][6]
        after_start = False
        for j in range(len(eras)):
            if start == eras[j]:
                after_start = True
            if after_start:
                era_to_dedication_dict[eras_name[eras[j]]].append(rows[i])
            if end == eras[j]:
                break

    return era_to_dedication_dict


def get_start_biases(db_path):
    writer = csv.writer()
    writer.writerow(
        [
            "CivilizationType",
            "BiasType",
            "TerrainType",
            "FeatureType",
            "ResourceType",
            "Tier",
            "Extra",
            "CustomPlacement",
        ]
    )

    connection = sqlite3.connect(db_path)
    crsr = connection.cursor()

    startBiasCustomQuery = "SELECT CivilizationType, 'Custom', Null AS TerrainType, Null AS FeatureType, Null AS ResourceType, Null AS Tier, Null AS Extra, CustomPlacement FROM StartBiasCustom"
    startBiasFeaturesQuery = "SELECT CivilizationType, 'Feature', Null AS TerrainType, FeatureType, Null AS ResourceType, Tier, Null AS Extra, Null AS CustomPlacement FROM StartBiasFeatures"
    startBiasNegativesQuery = "SELECT CivilizationType, 'Negative', TerrainType, FeatureType, ResourceType, Tier, Extra, Null AS CustomPlacement FROM StartBiasNegatives"
    startBiasResourcesQuery = "SELECT CivilizationType, 'Resources', Null AS TerrainType, Null AS FeatureType, ResourceType, Tier, Null AS Extra, Null AS CustomPlacement FROM StartBiasResources"
    startBiasRiversQuery = "SELECT CivilizationType, 'Rivers', Null AS TerrainType, Null AS FeatureType, NULL AS ResourceType, Tier, Null AS Extra, Null AS CustomPlacement FROM StartBiasRivers"
    startBiasTerrainsQuery = "SELECT CivilizationType, 'Terrains', TerrainType, Null AS FeatureType, Null AS ResourceType, Tier, Null AS Extra, Null AS CustomPlacement FROM StartBiasTerrains"

    crsr.execute(
        f"{startBiasCustomQuery} UNION {startBiasFeaturesQuery} UNION {startBiasNegativesQuery} UNION {startBiasResourcesQuery} UNION {startBiasRiversQuery} UNION {startBiasTerrainsQuery}"
    )
    rows = crsr.fetchall()
    writer.writerows(rows)
    connection.close()


def get_property_names(db_path, property_type, name_db):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(
    f"""SELECT np.Name, c.Name FROM Named{name_db} np
        	LEFT JOIN Named{property_type}Civilizations npc Using(Named{property_type}Type)
	        LEFT JOIN Civilizations c Using(CivilizationType)
    """
    )
    rows = crsr.fetchall()

    property_dict = {}
    for val in rows:
        if val[0] not in property_dict:
            property_dict[val[0]] = []
        if val[1] != None:
            property_dict[val[0]].append(val[1])

    connection.close()
    return property_dict

def get_buildings_per_district_list(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("""SELECT b.BuildingType,
            b.Name,
            b.Cost,
            b.PrereqDistrict,
            ds.Name,
            b.Description,
            b.Housing,
            b.Entertainment,
            b.Maintenance,
            b.CitizenSlots,
            byc.YieldType,
            byc.YieldChange,
            bcyc.YieldType,
	        bcyc.YieldChange,
         	gpc.Name,
	        bgpp.PointsPerTurn,
         	bgw.GreatWorkSlotType,
	        bgw.NumSlots,
         	bydc.OldYieldType,
	        bydc.NewYieldType,
         	bycbwp.YieldType,
	        bycbwp.YieldChange,
         	bxp2.EntertainmentBonusWithPower
        FROM BUILDINGS b
        LEFT JOIN Building_YieldChanges byc Using(BuildingType)
        LEFT JOIN Building_CitizenYieldChanges bcyc Using(BuildingType)
        LEFT JOIN Building_GreatPersonPoints bgpp Using(BuildingType)
        LEFT JOIN GreatPersonClasses gpc Using(GreatPersonClassType)
        LEFT JOIN Building_GreatWorks bgw Using(BuildingType)
        LEFT JOIN Building_YieldDistrictCopies bydc Using(BuildingType)
        LEFT JOIN Building_YieldChangesBonusWithPower bycbwp Using(BuildingType)
        LEFT JOIN Buildings_XP2 bxp2 Using(BuildingType)
        LEFT JOIN Districts ds On b.PrereqDistrict = ds.DistrictType
        WHERE b.IsWonder = 0 AND b.InternalOnly = 0
        Order BY b.COST
    """)
    rows = crsr.fetchall()
    for row in rows:
        district_name = row[4]
        building_name = row[1]
        if district_name not in res:
            res[district_name] = {}
        if building_name not in res[district_name]:
            res[district_name][building_name] = []
        res[district_name][building_name].append(row)
    return res

def get_great_people_list(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT GreatPersonIndividualType, Name, GreatPersonClassType, EraType, ActionCharges FROM GreatPersonIndividuals ORDER BY GreatPersonClassType, EraType, Name")
    rows = crsr.fetchall()

    crsr.execute("SELECT GreatPersonClassType, Name FROM GreatPersonClasses")
    gp_classes = crsr.fetchall()
    class_to_loc_dict = {}
    for row in gp_classes:
        class_to_loc_dict[row[0]] = row[1]

    eras = [
        "ERA_ANCIENT",
        "ERA_CLASSICAL",
        "ERA_MEDIEVAL",
        "ERA_RENAISSANCE",
        "ERA_INDUSTRIAL",
        "ERA_MODERN",
        "ERA_ATOMIC",
        "ERA_INFORMATION",
        "ERA_FUTURE",
    ]
    eras_name = get_eras_name_dict(eras, db_path)

    great_people_dict = {}
    for row in rows:
        gp_type_loc = class_to_loc_dict[row[2]]

        if gp_type_loc not in great_people_dict:
            great_people_dict[gp_type_loc] = {}
        gp_era = eras_name[row[3]]
        if gp_era not in great_people_dict[gp_type_loc]:
            great_people_dict[gp_type_loc][gp_era] = []
        great_people_dict[gp_type_loc][gp_era].append(row)
    connection.close()
    return great_people_dict

def get_great_people_great_works(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("""SELECT ga.GreatPersonIndividualType, gw.Name, gw.GreatWorkObjectType
	    FROM GreatPersonIndividuals ga
	    LEFT JOIN GreatWorks gw Using(GreatPersonIndividualType)
	    WHERE gw.Name Not NULL""")
    great_works = crsr.fetchall()
    for row in great_works:
        if row[0] not in res:
            res[row[0]] = []
        res[row[0]].append(row)
    return res

def get_great_people_modifier_dict(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(
        """SELECT ga.GreatPersonIndividualType, ga.ModifierId, Text, ActionEffectTextOverride, Value FROM GreatPersonIndividualActionModifiers ga
         LEFT JOIN ModifierStrings USING(ModifierId)
         LEFT JOIN GreatPersonIndividuals USING(GreatPersonIndividualType)
         LEFT JOIN (SELECT ModifierId, Value FROM ModifierArguments where Name='Amount' or Name='ScalingFactor') USING(ModifierId)"""
    )
    rows = crsr.fetchall()
    overridden = set()
    for gp, modifier, loc, action_override, amount in rows:
        amount = float(amount) if amount else 0
        if int(amount) == amount:
            amount = int(amount)
        res.setdefault(gp, [])
        if action_override:
            if action_override not in overridden:
                res[gp].append((action_override, amount))
                overridden.add(action_override)
        elif loc:
            res[gp].append((loc, amount))

    connection.close()
    return res

def get_alliance_list(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("""
      SELECT * FROM Alliances
                 """)
    rows = crsr.fetchall()
    connection.close()
    return rows

def get_alliance_effects(db_path, alliance_type):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(f"""
      SELECT AllianceType, ga.Name, LevelRequirement, Text FROM Alliances ga
		 LEFT JOIN AllianceEffects USING(AllianceType)
         LEFT JOIN (SELECT ModifierId, Value FROM ModifierArguments where Name='Amount') USING(ModifierId)
         LEFT JOIN ModifierStrings USING(ModifierId)
         WHERE ga.AllianceType = '{alliance_type}'
         AND Text is not NULL
         AND Context = 'Summary'
         ORDER BY LevelRequirement
                 """)
    rows = crsr.fetchall()
    res = {}
    res[1] = []
    res[2] = []
    res[3] = []
    for effect in rows:
        res[effect[2]].append((effect[3]))
    connection.close()
    return res

def get_unit_stats(db_path):
    with sqlite3.connect(db_path) as conn:
        crsr = conn.cursor()
        crsr.execute('''
        SELECT UnitType, PromotionClass, Name, BaseSightRange, BaseMoves, Combat, RangedCombat, Range, Bombard,
        Cost, Description, Maintenance, StrategicResource, ResourceCost,
        ResourceMaintenanceType, ResourceMaintenanceAmount, AntiAirCombat,
		BuildCharges, ReligiousStrength, SpreadCharges, ReligiousHealCharges,
        MandatoryObsoleteTech
        FROM Units LEFT JOIN Units_XP2 USING(UnitType) WHERE
		(FormationClass <> 'FORMATION_CLASS_CIVILIAN'  OR ReligiousStrength > 0)
        AND (TraitType <> 'TRAIT_BARBARIAN_BUT_SHOWS_UP_IN_PEDIA' OR TraitType IS NULL) ORDER BY Combat
        ''')
        rows = crsr.fetchall()
    rows[0] = (rows[0][0],'PROMOTION_CLASS_APOSTLE',) + rows[0][2:]
    rows[2] = (rows[2][0],'PROMOTION_CLASS_APOSTLE',) + rows[2][2:]
    rows[3] = (rows[3][0],'PROMOTION_CLASS_APOSTLE',) + rows[3][2:]
    res = {}
    for row in rows:
        unit_type, promo_cls = row[:2]
        res.setdefault(promo_cls, {})
        res[promo_cls][unit_type] = row[2:]
    return res

def get_unit_promotion_sets_dict(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(f"SELECT PromotionClass, Level, Column, UnitPromotionType, Name, Description FROM UnitPromotions")
    rows = crsr.fetchall()
    for row in rows:
        res.setdefault(row[0], {})
        res[row[0]].setdefault(row[1], [])
        res[row[0]][row[1]].append(row[2:])
    connection.close()
    return res

def get_policies(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(
        f"""SELECT GovernmentSlotType
            ,RequiresGovernmentUnlock
            ,RequiresDarkAge
            ,PolicyType
            ,PrereqCivic
            ,p.Description
            ,p.Name
            ,ObsoletePolicy
        FROM Policies p
        LEFT JOIN Policies_XP1 USING (PolicyType)
        LEFT JOIN ObsoletePolicies USING (PolicyType)
        LEFT JOIN Civics c ON CivicType = PrereqCivic
        ORDER BY Cost
        """)
    rows = crsr.fetchall()
    for row in rows:
        if row[2]:
            policy_type = 'DARKAGE'
        elif row[0].endswith('GREAT_PERSON'):
            policy_type = 'WILDCARD'
        else:
            policy_type = row[0][5:]
        res.setdefault(policy_type, {})
        if row[3] in res[policy_type]:
            res[policy_type][row[3]][-1].append(row[-1])
            continue
        prereq = None if row[1] else row[4]
        res[policy_type][row[3]] = [prereq, *row[5:7], [row[7]] if row[7] else []]
    connection.close()
    return res

def get_congress_options(db_path):
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute(
        f"""SELECT *
        FROM Resolutions
        WHERE InjectionOnly=0
        ORDER BY NAME
        """)
    rows = crsr.fetchall()
    connection.close()
    return rows

def get_techs_per_era(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT TechnologyType, Name, EraType, UITreeRow FROM Technologies ORDER BY EraType, Cost")
    rows = crsr.fetchall()
    for row in rows:
        era_type = row[2]
        if era_type not in res:
            res[era_type] = []
        res[era_type].append(row)
    connection.close()
    return res

def get_tech_prereqs(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT Technology, PrereqTech, Name FROM TechnologyPrereqs tp LEFT JOIN Technologies t On tp.PrereqTech = t.TechnologyType")
    rows = crsr.fetchall()
    for row in rows:
        tech = row[0]
        if tech not in res:
            res[tech] = []
        res[tech].append(row)
    connection.close()
    return res

def get_civic_prereqs(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT Civic, PrereqCivic, Name FROM CivicPrereqs tp LEFT JOIN Civics t On tp.PrereqCivic = t.CivicType")
    rows = crsr.fetchall()
    for row in rows:
        civic = row[0]
        if civic not in res:
            res[civic] = []
        res[civic].append(row)
    connection.close()
    return res

def get_civics_per_era(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT CivicType, Name, EraType, UITreeRow FROM Civics ORDER BY EraType, Cost")
    rows = crsr.fetchall()
    for row in rows:
        era_type = row[2]
        if era_type not in res:
            res[era_type] = []
        res[era_type].append(row)
    connection.close()
    return res

def get_civic_policies(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT PrereqCivic, Name, Description, GovernmentSlotType, PolicyType FROM Policies")
    rows = crsr.fetchall()
    for row in rows:
        prereq_civic = row[0]
        if prereq_civic not in res:
            res[prereq_civic] = []
        res[prereq_civic].append(row)
    connection.close()
    return res

def get_obsolete_policies(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT p1.Name, op.ObsoletePolicy FROM Policies p1 LEFT JOIN ObsoletePolicies op USING (PolicyType)")
    rows = crsr.fetchall()
    for row in rows:
        if row[1] is None:
            continue
        policy = row[0]
        if policy not in res:
            res[policy] = []
        res[policy].append(row)
    connection.close()
    return res

def get_techcivic_boosts(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT TechnologyType, CivicType, TriggerDescription FROM Boosts")
    rows = crsr.fetchall()
    for row in rows:
        for i in [0, 1]:
            if row[i] != None:
                res[row[i]] = row
    connection.close()
    return res

def get_units_per_techcivic(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT UnitType, PrereqTech, PrereqCivic, Name FROM Units")
    rows = crsr.fetchall()
    for row in rows:
        for i in [1, 2]:
            if row[i] not in res:
                res[row[i]] = []
            res[row[i]].append(row)
    connection.close()
    return res

def get_buildings_per_techcivic(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT BuildingType, PrereqTech, PrereqCivic, Name FROM Buildings WHERE IsWonder = 0 AND InternalOnly = 0")
    rows = crsr.fetchall()
    for row in rows:
        for i in [1, 2]:
            if row[i] not in res:
                res[row[i]] = []
            res[row[i]].append(row)
    connection.close()
    return res

def get_wonders_per_techcivic(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT BuildingType, PrereqTech, PrereqCivic, Name FROM Buildings WHERE IsWonder = 1 AND InternalOnly = 0")
    rows = crsr.fetchall()
    for row in rows:
        for i in [1, 2]:
            if row[i] not in res:
                res[row[i]] = []
            res[row[i]].append(row)
    connection.close()
    return res

def get_districts_per_techcivic(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT DistrictType, PrereqTech, PrereqCivic, Name FROM Districts WHERE InternalOnly = 0")
    rows = crsr.fetchall()
    for row in rows:
        for i in [1, 2]:
            if row[i] not in res:
                res[row[i]] = []
            res[row[i]].append(row)
    connection.close()
    return res

def get_improvements(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("""SELECT ImprovementType, Name, imp.PrereqTech, imp.PrereqCivic, Description, PlunderType, PlunderAmount,
                           Housing, SameAdjacentValid, BuildInLine, CanBuildOutsideTerritory, BuildOnFrontier,
                           AirSlots, DefenseModifier, GrantFortification, MinimumAppeal, Coast,
                           YieldFromAppeal, YieldFromAppealPercent, WeaponSlots, ReligiousUnitHealRate, Appeal,
                           OnePerCity, ValidAdjacentTerrainAmount, Domain, AdjacentSeaResource,
                           RequiresAdjacentBonusOrLuxury, Workable, AdjacentToLand, Removable, OnlyOpenBorders,
                           TilesRequired
                    FROM Improvements imp
                    WHERE RemoveOnEntry = 0 AND ImprovementType != 'IMPROVEMENT_LIME_THULE_WHALESPERM'
                """)
    rows = crsr.fetchall()
    res = []
    for row in rows:
        data = {
            'ImprovementType': row[0],
            'Name': row[1],
            'PrereqTech': row[2],
            'PrereqCivic': row[3],
            'Description': row[4],
            'PlunderType': row[5],
            'PlunderAmount': row[6],
            'Housing': row[7],
            'SameAdjacentValid': row[8],
            'BuildInLine': row[9],
            'CanBuildOutsideTerritory': row[10],
            'BuildOnFrontier': row[11],
            'AirSlots': row[12],
            'DefenseModifier': row[13],
            'GrantFortification': row[14],
            'MinimumAppeal': row[15],
            'Coast': row[16],
            'YieldFromAppeal': row[17],
            'YieldFromAppealPercent': row[18],
            'WeaponSlots': row[19],
            'ReligiousUnitHealRate': row[20],
            'Appeal': row[21],
            'OnePerCity': row[22],
            'ValidAdjacentTerrainAmount': row[23],
            'Domain': row[24],
            'AdjacentSeaResource': row[25],
            'RequiresAdjacentBonusOrLuxury': row[26],
            'Workable': row[27],
            'AdjacentToLand': row[28],
            'Removable': row[29],
            'OnlyOpenBorders': row[30],
            'TilesRequired': row[31],
        }
        crsr.execute(f"""SELECT ImprovementType, YieldType, YieldChange FROM Improvement_YieldChanges
                        WHERE ImprovementType = '{row[0]}'""")
        yield_changes = crsr.fetchall()
        data['YieldChanges'] = []
        for yc in yield_changes:
            data['YieldChanges'].append({
                'YieldType': yc[1],
                'YieldChange': yc[2]
                })
        crsr.execute(f"""SELECT ImprovementType, YieldType, BonusYieldChange, PrereqTech, PrereqCivic FROM Improvement_BonusYieldChanges
                        WHERE ImprovementType = '{row[0]}'""")
        bonus_yield_changes = crsr.fetchall()
        data['BonusYieldChanges'] = []
        for byc in bonus_yield_changes:
            data['BonusYieldChanges'].append(
                {
                    'YieldType': byc[1],
                    'BonusYieldChange': byc[2],
                    'PrereqTech': byc[3],
                    'PrereqCivic': byc[4]
                })
        crsr.execute(f"""SELECT ImprovementType, TourismSource, PrereqTech, ScalingFactor FROM Improvement_Tourism
                        WHERE ImprovementType = '{row[0]}'""")
        tourism = crsr.fetchall()
        data['Tourism'] = []
        for it in tourism:
            data['Tourism'].append({
                    'TourismSource': it[1],
                    'PrereqTech': it[2],
                    'ScalingFactor': it[3]
                })
        crsr.execute(f"""SELECT ImprovementType, TerrainType FROM Improvement_ValidAdjacentTerrains
                        WHERE ImprovementType = '{row[0]}'""")
        valid_adjacent_terrains = crsr.fetchall()
        data['ValidAdjacentTerrains'] = []
        for ivat in valid_adjacent_terrains:
            data['ValidAdjacentTerrains'].append({
                    'TerrainType': ivat[1]
                })
        crsr.execute(f"""SELECT ImprovementType, UnitType FROM Improvement_ValidBuildUnits
                        WHERE ImprovementType = '{row[0]}'""")
        valid_build_units = crsr.fetchall()
        data['ValidBuildUnits'] = []
        for ivbu in valid_build_units:
            data['ValidBuildUnits'].append({
                    'UnitType': ivbu[1]
                })
        crsr.execute(f"""SELECT ImprovementType, FeatureType, PrereqCivic FROM Improvement_ValidFeatures
                        WHERE ImprovementType = '{row[0]}'""")
        valid_features = crsr.fetchall()
        data['ValidFeatures'] = []
        for ivf in valid_features:
            data['ValidFeatures'].append({
                    'FeatureType': ivf[1],
                    'PrereqCivic': ivf[2]
                })
        crsr.execute(f"""SELECT ImprovementType, TerrainType, PrereqTech, PrereqCivic FROM Improvement_ValidTerrains
                        WHERE ImprovementType = '{row[0]}'""")
        valid_terrains = crsr.fetchall()
        data['ValidTerrains'] = []
        for ivt in valid_terrains:
            data['ValidTerrains'].append({
                    'TerrainType': ivt[1],
                    'PrereqTech': ivt[2],
                    'PrereqCivic': ivt[3]
                })
        res.append(data)

    connection.close()
    return res

def get_improvements_per_techcivic(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT ImprovementType, PrereqTech, PrereqCivic, Name FROM Improvements")
    rows = crsr.fetchall()
    for row in rows:
        for i in [1, 2]:
            if row[i] not in res:
                res[row[i]] = []
            res[row[i]].append(row)
    connection.close()
    return res

def get_improvement_buffs_per_techcivic(db_path):
    res = {}
    connection = sqlite3.connect(db_path)

    crsr = connection.cursor()
    crsr.execute("SELECT ImprovementType, YieldType, BonusYieldChange, byc.PrereqTech, byc.PrereqCivic, imp.Name FROM Improvement_BonusYieldChanges byc LEFT JOIN Improvements imp USING(ImprovementType)")
    rows = crsr.fetchall()
    for row in rows:
        for i in [3, 4]:
            if row[i] not in res:
                res[row[i]] = []
            res[row[i]].append(row)
    connection.close()
    return res
