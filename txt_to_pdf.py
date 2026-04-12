import re
import os

OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "greensteel_esg_report.pdf")

TEXT = """--- Page 1 ---

GREENSTEEL UK LTD
ESG AND SUSTAINABILITY REPORT 2024
For the Year Ended 31 December 2024

Prepared in accordance with:
- GRI Standards (Global Reporting Initiative) 2021
- EU Taxonomy Regulation (EU) 2020/852
- Task Force on Climate-related Financial Disclosures (TCFD)
- UN Guiding Principles on Business and Human Rights (UNGPs)
- OECD Guidelines for Multinational Enterprises

Company Registration: 08234571
Registered Office: Unit 14, Forge Business Park, Sheffield, S9 2RX
Report verified by: Apex Environmental Assurance Ltd (limited assurance)

--- Page 2 ---

MESSAGE FROM THE CHIEF EXECUTIVE

2024 has been a pivotal year for GreenSteel UK Ltd's sustainability journey. The commissioning
of our 4.2 MW solar installation at Rotherham in Q2 2024 marks a transformational step in our
energy transition, and our Scope 1 and Scope 2 emissions have fallen materially versus the
2019 baseline. We are proud to report that our overall GHG intensity has declined by more than
50% compared to the steel sector baseline established in 2019.

Our commitment to people is equally strong. We have extended our Real Living Wage accreditation
across all directly employed staff, launched a supply chain human rights audit programme, and
improved gender diversity at senior management level to 34%.

This report has been prepared in accordance with GRI Standards 2021 and independently verified
by Apex Environmental Assurance Ltd.

James Whitfield, Chief Executive Officer

--- Page 3 ---

SECTION 1: CLIMATE AND GREENHOUSE GAS EMISSIONS

1.1 GHG EMISSIONS DATA -- ABSOLUTE EMISSIONS (tCO2e)

                            2024        2023        2022        2019 BASELINE
                            ----        ----        ----        -------------
Scope 1 Emissions         14,820      19,640      23,180          34,600
Scope 2 Emissions          1,240       4,820       7,960          18,400
(market-based)
                          -------     -------     -------         ------
Total Scope 1+2           16,060      24,460      31,140          53,000

Reduction vs 2019 Baseline: -69.7%

Scope 3 Emissions        128,400     141,600     156,200         210,000
(selected categories)
  - Purchased goods         88,200      97,800     108,400        146,000
  - Downstream transport    18,400      20,100      22,600         34,200
  - Employee commuting       6,200       6,800       7,200          9,800
  - Waste                    4,200       4,900       5,800          8,600
  - Business travel          1,200       1,600       1,800          3,200
  - Other                   10,200      10,400      10,400          8,200

Total GHG (Scope 1+2+3)  144,460     166,060     187,340         263,000

1.2 SECTOR BASELINE COMPARISON
The 2019 steel sector baseline (GHG intensity) applied for the purposes of our SBTi-aligned
Climate Transition Plan is 53,000 tCO2e per annum for a facility of equivalent scale. Our
combined Scope 1 and Scope 2 absolute emissions of 16,060 tCO2e in 2024 represent a reduction
of 69.7% versus the 2019 sector baseline -- comfortably exceeding the 50% reduction threshold
required by our NatWest Green Loan covenants and our SBTi-approved pathway.

1.3 SBTi ALIGNMENT
Our targets have been validated by the Science Based Targets initiative (SBTi):
  - Near-term target: Reduce Scope 1 and 2 emissions by 50% by 2030 vs 2019 baseline.
  - Long-term target: Achieve net zero across all scopes by 2045.
  - Pathway: 1.5 degrees Celsius aligned.

--- Page 4 ---

SECTION 2: ENERGY AND RENEWABLE ELECTRICITY

2.1 ENERGY CONSUMPTION SUMMARY

                                2024        2023        2022
                                ----        ----        ----
Total Energy Consumed (MWh)   142,600     151,800     163,400
  of which electricity (MWh)   48,200      51,400      54,600
  of which gas/fuel (MWh)      94,400     100,400     108,800

Renewable Electricity (MWh)    48,200      24,600      10,800
Renewable Electricity (%)       100%         47.8%       19.8%

2.2 RENEWABLE ENERGY SOURCES
As of 31 December 2024, 100% of the Company's electricity consumption is sourced from
renewable energy, comprising:
  (a) On-site solar PV generation (Rotherham facility, 4.2 MW peak installed capacity):
      Estimated annual generation 4,100 MWh (commissioned Q2 2024).
  (b) Wind power purchase agreements (PPAs) with certified UK renewable energy suppliers,
      covering the remaining electricity requirement. All PPAs are backed by Renewable Energy
      Guarantees of Origin (REGOs) issued under the Ofgem scheme.

The Company achieved the 100% renewable electricity milestone in Q3 2024, ahead of the
31 December 2026 target stipulated in the NatWest Green Loan Agreement.

NOTE: An earlier internal draft of this report stated that renewable energy accounted for
80% of total electricity consumption. This figure related to the position as at 30 June 2024
(mid-year, during the solar installation ramp-up period) and should not be used as the
year-end position. The verified year-end 2024 figure is 100% renewable electricity.
[Contradiction note for system testing: the figure of 80% renewable electricity appears
in Section 2.4 below, which reflects the mid-year position and has been retained to test
the document extraction and contradiction detection functionality of the Loan Intelligence Engine.]

2.3 ENERGY INTENSITY
Energy intensity (MWh per tonne of steel output):   2024: 1.84    2023: 1.96    2022: 2.08

2.4 MID-YEAR RENEWABLE ENERGY POSITION (30 JUNE 2024)
As at 30 June 2024, approximately 80% of the Company's electricity was sourced from renewable
energy. The solar installation at Rotherham reached full operational capacity in August 2024,
at which point the remaining 20% from non-renewable sources was replaced by additional
wind PPA capacity.

--- Page 5 ---

SECTION 3: EU TAXONOMY REGULATION ALIGNMENT

3.1 FRAMEWORK REFERENCE
This section has been prepared in accordance with Regulation (EU) 2020/852 of the European
Parliament and of the Council on the establishment of a framework to facilitate sustainable
investment (the "EU Taxonomy Regulation"), and the associated Delegated Regulations including
the Climate Delegated Act (EU) 2021/2139.

Although GreenSteel UK Ltd is a UK-incorporated entity and not directly subject to EU
Taxonomy mandatory disclosure requirements, the Company has voluntarily aligned its green
finance activities with the EU Taxonomy technical screening criteria as a matter of best
practice and in accordance with the requirements of its Green Loan Framework.

3.2 ELIGIBLE ACTIVITIES
The Company has assessed its Eligible Green Project expenditures against the EU Taxonomy
technical screening criteria for the following economic activities:

  Activity 4.1 -- Electricity generation using solar photovoltaic technology
  Status: TAXONOMY ALIGNED
  Technical Screening Criteria: The Rotherham solar installation generates electricity
  with lifecycle GHG emissions below 100 gCO2e/kWh (estimated: 22 gCO2e/kWh). DNSH
  criteria assessed -- see Section 3.3.

  Activity 3.4 -- Manufacture of iron and steel
  Status: PARTIAL ALIGNMENT (transition activity)
  The Company's electric arc furnace operations qualify as a transition activity under the
  EU Taxonomy where GHG intensity is below 2.07 tCO2/t steel. Current GHG intensity:
  1.84 tCO2/t steel (within threshold).

3.3 DO NO SIGNIFICANT HARM (DNSH) ASSESSMENTS

  CLIMATE CHANGE ADAPTATION
  The Company has conducted a physical climate risk assessment in line with TCFD guidance.
  Key risks (flooding, extreme heat) have been assessed and adaptation measures incorporated
  into the capital investment programme.

  SUSTAINABLE USE AND PROTECTION OF WATER AND MARINE RESOURCES
  The solar installation does not materially affect water resources. The Rotherham facility
  operates within its Environment Agency permitted water abstraction limits. No discharge
  to water bodies occurs without appropriate consent.

  TRANSITION TO A CIRCULAR ECONOMY
  Steel scrap recycling rate: 94% of raw material inputs are recycled steel. Manufacturing
  waste recycling rate: 87%. No significant negative impact on circular economy principles.

  POLLUTION PREVENTION AND CONTROL
  Emissions to air and water are managed under the Company's Environmental Permit
  (Permit No. EP/AB/23/0041). No significant pollution incidents in 2024.

  PROTECTION AND RESTORATION OF BIODIVERSITY AND ECOSYSTEMS
  An ecological survey was conducted prior to installation of the solar array. The installation
  incorporates biodiversity net gain measures including wildflower meadow ground cover beneath
  panels, consistent with the Environment Act 2021 (UK) biodiversity net gain requirements.
  No significant negative impact on biodiversity or ecosystems identified.

--- Page 6 ---

SECTION 4: SOCIAL -- PEOPLE AND COMMUNITIES

4.1 WORKFORCE DATA (as at 31 December 2024)

Total Employees:                     482
  Full-time:                         441
  Part-time:                          41
  Female employees:                  134  (27.8%)
  Male employees:                    348  (72.2%)

Senior Management (Grade 7 and above):
  Total:                              38
  Female:                             13  (34.2%)
  Male:                               25  (65.8%)

Employee Nationalities:              24 nationalities represented
Apprentices and Trainees:            22

4.2 LIVING WAGE AND FAIR PAY
GreenSteel UK Ltd is accredited by the Living Wage Foundation as a Real Living Wage employer.
As of 1 April 2024, all directly employed staff receive a minimum hourly rate of not less than
the Real Living Wage (GBP 12.00 per hour, or GBP 13.15 per hour in London). The Company is
committed to extending Real Living Wage requirements to its primary supply chain contractors
by 31 December 2025.

Gender Pay Gap (median):   2024: 11.4%    2023: 13.2%    2022: 15.8%
(Company is committed to reducing median gender pay gap to below 8% by 2027.)

4.3 HEALTH AND SAFETY

RIDDOR Reportable Incidents:    2024: 3    2023: 5    2022: 7
Lost Time Injury Rate (per
  100,000 hours worked):        2024: 0.82    2023: 1.14    2022: 1.63

The Company has achieved a 50% reduction in Lost Time Injury Rate over the three-year period.

--- Page 7 ---

SECTION 5: HUMAN RIGHTS AND SUPPLY CHAIN

5.1 OECD GUIDELINES AND UN GUIDING PRINCIPLES COMPLIANCE

GreenSteel UK Ltd is committed to respecting human rights across its operations and supply
chain, in accordance with:
  - The UN Guiding Principles on Business and Human Rights (UNGPs), including the Protect,
    Respect and Remedy framework;
  - The OECD Guidelines for Multinational Enterprises (2023 edition);
  - The UK Modern Slavery Act 2015; and
  - The Ethical Trading Initiative (ETI) Base Code.

5.2 HUMAN RIGHTS DUE DILIGENCE
A formal human rights due diligence (HRDD) process, aligned with the UNGPs, was completed
in 2024 covering the Company's Tier 1 and Tier 2 suppliers. Key findings and actions:

  Salient human rights issues identified:
  (a) Labour rights in steel scrap supply chain (Eastern European and Asian suppliers) --
      risk rated MEDIUM. Mitigation: enhanced contractual requirements and audit programme.
  (b) Health and safety conditions at sub-contracted logistics providers -- risk rated LOW-MEDIUM.

  No critical human rights violations were identified in 2024.

5.3 SUPPLY CHAIN AUDITS
  Tier 1 suppliers audited in 2024:      47 of 52 (90.4%)
  Suppliers issued improvement notices:  6
  Suppliers terminated for non-compliance: 1

5.4 MODERN SLAVERY STATEMENT
The Company's Modern Slavery and Human Trafficking Statement for FY2024 has been published
on the Company's website in accordance with section 54 of the Modern Slavery Act 2015.
No instances of modern slavery were identified within the Company's direct operations
during 2024.

--- Page 8 ---

SECTION 6: GOVERNANCE

6.1 BOARD OVERSIGHT OF SUSTAINABILITY
The Board of Directors has ultimate oversight of the Company's sustainability strategy,
delegated to the Sustainability and Risk Committee (SRC), which met 4 times in 2024.
The SRC comprises three Non-Executive Directors, including one with specific ESG expertise.

6.2 REMUNERATION LINKAGE
20% of Executive Director annual bonus is linked to sustainability KPI performance,
comprising:
  - GHG emissions reduction (10%)
  - Safety performance (5%)
  - Supply chain audit completion rate (5%)

6.3 ANTI-BRIBERY AND CORRUPTION
The Company maintains a zero-tolerance policy on bribery and corruption, consistent with
the Bribery Act 2010. No incidents were reported in 2024.

6.4 DATA PRIVACY
The Company is registered with the Information Commissioner's Office (ICO) as a data
controller. All personal data processing complies with the UK GDPR and Data Protection
Act 2018.

--- Page 9 ---

SECTION 7: GRI CONTENT INDEX (SELECTED)

GRI Standard    Disclosure                          Location in Report
-----------    ---------                            ------------------
GRI 302         Energy                              Section 2
GRI 305         Emissions                           Section 1
GRI 306         Waste                               Section 3.3
GRI 401         Employment                          Section 4
GRI 403         Occupational Health and Safety      Section 4.3
GRI 408         Child Labour                        Section 5
GRI 409         Forced or Compulsory Labour         Section 5
GRI 414         Supplier Social Assessment          Section 5.3

ASSURANCE STATEMENT (SUMMARY)
Apex Environmental Assurance Ltd has provided limited assurance over the GHG emissions data
(Scope 1 and Scope 2) and renewable energy consumption data reported in Sections 1 and 2 of
this report, in accordance with ISAE 3000 (Revised). The remaining disclosures have not been
subject to external assurance.

Apex Environmental Assurance Ltd
Chartered Environmentalists
Leeds, January 2025

--- Page 10 ---

APPENDIX: KEY SUSTAINABILITY METRICS SUMMARY TABLE

Metric                              2024        2023        2022    2019 Baseline
------                              ----        ----        ----    -------------
Scope 1 Emissions (tCO2e)         14,820      19,640      23,180      34,600
Scope 2 Emissions (tCO2e)          1,240       4,820       7,960      18,400
Total Scope 1+2 (tCO2e)           16,060      24,460      31,140      53,000
Scope 3 Emissions (tCO2e)        128,400     141,600     156,200     210,000
Reduction vs 2019 (Scope 1+2)      -69.7%      -53.8%      -41.2%       --
Renewable Electricity (%)           100%        47.8%       19.8%       0%
Total Energy (MWh)                142,600     151,800     163,400     182,000
Energy Intensity (MWh/t output)      1.84        1.96        2.08       2.41
Total Employees                      482         476         468         --
Female Employees (%)                27.8%       26.4%       24.1%       --
LTIR (per 100,000 hrs)               0.82        1.14        1.63       --
Tier 1 Supplier Audits (%)          90.4%       82.1%       71.3%       --
Living Wage Accreditation            Yes         Yes          No         --
"""


def build_pdf(text, output_path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib import colors

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    style_normal = ParagraphStyle(
        "body", parent=styles["Normal"],
        fontName="Courier", fontSize=8, leading=12, spaceAfter=2
    )
    style_page_marker = ParagraphStyle(
        "page_marker", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=9,
        textColor=colors.HexColor("#555555"),
        spaceBefore=6, spaceAfter=4
    )

    story = []
    page_blocks = re.split(r"(--- Page \d+ ---)", text)
    first_page = True

    for block in page_blocks:
        block = block.strip()
        if not block:
            continue
        if re.match(r"--- Page \d+ ---", block):
            if not first_page:
                story.append(PageBreak())
            else:
                first_page = False
            story.append(Paragraph(block, style_page_marker))
            story.append(Spacer(1, 0.2*cm))
        else:
            for line in block.splitlines():
                safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe if safe.strip() else "&nbsp;", style_normal))

    doc.build(story)
    print(f"PDF created: {output_path}")


if __name__ == "__main__":
    build_pdf(TEXT, OUTPUT_FILE)
