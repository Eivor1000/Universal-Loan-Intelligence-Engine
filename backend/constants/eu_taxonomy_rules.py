"""
EU Taxonomy technical screening criteria per sector and activity.

Used by the Green Verifier to classify ESG claims as:
  VERIFIED        - meets the technical screening threshold
  FAILS_TAXONOMY  - does not meet the minimum threshold (reason stated)
  UNVERIFIABLE    - insufficient data to verify (what is missing stated)

Sources: EU Taxonomy Regulation (EU) 2020/852 and associated Delegated Acts.
These criteria are encoded as fixed rules and do not connect to live regulatory databases.
"""

EU_TAXONOMY_RULES: dict[str, dict] = {
    "renewable_energy": {
        "activity": "Electricity generation from renewable sources",
        "objective": "Climate Change Mitigation",
        "substantial_contribution_criteria": (
            "The facility must generate electricity exclusively (100%) from renewable "
            "energy sources (solar, wind, hydro, geothermal, tidal, or biomass meeting "
            "sustainability criteria). A target of 80% does NOT qualify for Substantial Contribution."
        ),
        "dnsh_criteria": [
            "Must not significantly harm biodiversity or ecosystems at the installation site.",
            "Water consumption must be minimised and monitored.",
            "End-of-life equipment must be recyclable (circular economy check).",
        ],
        "minimum_social_safeguards": (
            "Must comply with OECD Guidelines on Multinational Enterprises and "
            "UN Guiding Principles on Business and Human Rights."
        ),
        "verification_signals": [
            "proportion_renewable_energy",
            "renewable_energy_certificate",
            "ppa_agreement",
            "energy_audit_report",
        ],
    },
    "manufacturing_ghg_reduction": {
        "activity": "Manufacturing — GHG intensity reduction",
        "objective": "Climate Change Mitigation",
        "substantial_contribution_criteria": (
            "Must demonstrate GHG intensity reduction of at least 50% versus the sector "
            "baseline published in the EU Taxonomy Delegated Act for the relevant NACE code, "
            "OR demonstrate alignment with a 1.5°C pathway per SBTi (Science Based Targets "
            "initiative) methodology with a verified target."
        ),
        "dnsh_criteria": [
            "Must not increase water stress in high water-risk areas.",
            "Must not increase pollution to air, water, or soil above baseline.",
            "Waste generated must be minimised and managed per circular economy principles.",
        ],
        "minimum_social_safeguards": (
            "Must comply with OECD Guidelines on Multinational Enterprises and "
            "UN Guiding Principles on Business and Human Rights."
        ),
        "verification_signals": [
            "ghg_intensity_baseline_comparison",
            "sbti_verified_target",
            "scope_1_2_emissions_data",
            "third_party_verification_report",
        ],
    },
    "buildings_energy_performance": {
        "activity": "Construction or renovation of buildings",
        "objective": "Climate Change Mitigation",
        "substantial_contribution_criteria": (
            "For new buildings: must achieve Energy Performance Certificate (EPC) class A, "
            "OR be within the top 15% of the national building stock in terms of primary "
            "energy demand (supported by an EPC or equivalent). "
            "For renovations: must achieve at least a 30% reduction in primary energy demand."
        ),
        "dnsh_criteria": [
            "Must use climate-resilient materials appropriate to local climate projections.",
            "Must meet water efficiency standards (e.g., water meters, efficient fixtures).",
            "Must comply with waste management requirements during construction.",
        ],
        "minimum_social_safeguards": (
            "Must comply with OECD Guidelines on Multinational Enterprises and "
            "UN Guiding Principles on Business and Human Rights."
        ),
        "verification_signals": [
            "epc_certificate_rating",
            "building_energy_audit",
            "primary_energy_demand_kwh_per_sqm",
            "breeam_or_leed_certification",
        ],
    },
    "transport_low_emission": {
        "activity": "Low-carbon transport infrastructure or fleet",
        "objective": "Climate Change Mitigation",
        "substantial_contribution_criteria": (
            "Road transport: vehicles must be zero-emission (battery electric or fuel cell hydrogen). "
            "Rail: electric rail on decarbonised grid qualifies. "
            "Aviation and shipping: no substantial contribution criterion is currently defined "
            "under the Taxonomy — claims in these sub-sectors are UNVERIFIABLE under current rules."
        ),
        "dnsh_criteria": [
            "Must not significantly harm biodiversity at infrastructure sites.",
            "Must account for end-of-life battery recycling for electric vehicles.",
        ],
        "minimum_social_safeguards": (
            "Must comply with OECD Guidelines on Multinational Enterprises and "
            "UN Guiding Principles on Business and Human Rights."
        ),
        "verification_signals": [
            "fleet_emission_data_gco2_per_km",
            "ev_charging_infrastructure",
            "vehicle_registration_certificates",
        ],
    },
    "waste_management": {
        "activity": "Waste collection, treatment, and recycling",
        "objective": "Transition to a Circular Economy",
        "substantial_contribution_criteria": (
            "Must achieve recycling or recovery rates of at least 50% by weight for "
            "non-hazardous waste streams. For hazardous waste, must demonstrate licensed "
            "treatment with documented chain of custody. "
            "Landfill operations do not qualify."
        ),
        "dnsh_criteria": [
            "Must prevent soil and groundwater contamination at all sites.",
            "Must not increase GHG emissions above sector baseline.",
            "Must not harm protected biodiversity areas.",
        ],
        "minimum_social_safeguards": (
            "Must comply with OECD Guidelines on Multinational Enterprises and "
            "UN Guiding Principles on Business and Human Rights."
        ),
        "verification_signals": [
            "recycling_rate_by_weight",
            "waste_audit_report",
            "regulator_compliance_certificates",
        ],
    },
}


# Sector-to-applicable-criteria mapping
# Used to select the relevant rule set for a company's sector
SECTOR_CRITERIA_MAP: dict[str, list[str]] = {
    "Energy": ["renewable_energy"],
    "Manufacturing": ["manufacturing_ghg_reduction"],
    "Real Estate": ["buildings_energy_performance"],
    "Construction": ["buildings_energy_performance"],
    "Transport": ["transport_low_emission"],
    "Retail": ["manufacturing_ghg_reduction", "waste_management"],
    "Technology": ["manufacturing_ghg_reduction"],
    "Healthcare": ["manufacturing_ghg_reduction", "waste_management"],
    "Agriculture": ["manufacturing_ghg_reduction", "waste_management"],
    "Financial Services": [],  # Financial services use a separate Taxonomy framework
}


def get_criteria_for_sector(sector: str) -> list[dict]:
    """
    Returns the list of applicable EU Taxonomy rule dicts for a given sector.
    Falls back to manufacturing GHG reduction as the most broadly applicable criterion.
    """
    keys = SECTOR_CRITERIA_MAP.get(sector, ["manufacturing_ghg_reduction"])
    return [EU_TAXONOMY_RULES[k] for k in keys if k in EU_TAXONOMY_RULES]
