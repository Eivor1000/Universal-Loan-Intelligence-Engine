"""
EU Taxonomy technical screening criteria encoded as fixed rules.
Used by the green loan verification module to assess ESG claims.
Source: EU Taxonomy Regulation (EU) 2020/852 and Delegated Acts.
"""

EU_TAXONOMY_RULES: dict[str, str] = {
    "Climate Change Mitigation": (
        "An activity substantially contributes to climate change mitigation if it: "
        "(a) generates, transmits, stores, distributes or uses renewable energy; "
        "(b) improves energy efficiency; "
        "(c) increases clean or climate-neutral mobility; "
        "(d) switches to the use of renewables or low-carbon energy in industrial processes; "
        "(e) captures and utilises or stores CO2; "
        "(f) relates to carbon-neutral buildings. "
        "Key metric: GHG emission reduction must be verifiable against a credible baseline. "
        "Do No Significant Harm (DNSH) to other objectives must be satisfied."
    ),
    "Climate Change Adaptation": (
        "An activity substantially contributes to adaptation if it includes physical climate "
        "risk assessments using IPCC or equivalent scenarios and implements adaptation solutions "
        "that do not adversely affect other people, nature or assets. "
        "The adaptation solutions must be evidence-based and use best available science."
    ),
    "Sustainable Use and Protection of Water": (
        "Activities must achieve good water status or prevent deterioration. "
        "Water use efficiency improvements must be quantified in m³ per unit of output. "
        "Discharge treatments must meet applicable water quality standards. "
        "New infrastructure must not increase net water withdrawal in water-stressed areas."
    ),
    "Transition to a Circular Economy": (
        "Activities must demonstrably increase re-use, repair, recycling rates, or "
        "reduce primary material use. Claims must be quantified (e.g. X% recycled content, "
        "Y tonnes of waste diverted from landfill). "
        "Product durability extension must be measurable."
    ),
    "Pollution Prevention and Control": (
        "Activities must prevent or reduce air, water, soil, waste, noise or light pollution. "
        "Quantified reduction targets must reference a baseline year. "
        "Chemicals management must comply with REACH and equivalent regulations."
    ),
    "Protection and Restoration of Biodiversity and Ecosystems": (
        "Activities must protect, restore or enhance biodiversity. "
        "Claims must reference specific ecosystems and measurable KPIs (e.g. hectares restored). "
        "Activities must not adversely affect protected habitats or species under the "
        "Habitats or Birds Directives."
    ),
}
