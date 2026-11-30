"""Curated sample product presets for the interactive demo UI."""

from __future__ import annotations

from backend.schemas import GenerateRequest, PresetProduct

PRESETS: list[PresetProduct] = [
    PresetProduct(
        id="ice-maker-bracket",
        label="Ice Maker Filter Bracket",
        payload=GenerateRequest(
            title="LASCO 37-2201 PCM Inline Ice Maker Filter Mounting Bracket for 2-Inch Diameter Filters, White",
            brand="LASCO",
            product_type="Freezer Parts & Accessories",
            part_number="37-2201",
            material="Plastic",
            color="White",
            specs_text="dimensions: 0.67 x 1.8 x 2.42 inches; weight: 0.634 ounces",
            features=[
                "Ice maker water filter bracket",
                "Fits 2-Inch ice maker filters",
                "Use to securely mount ice maker filters",
                "Ice maker filter snaps easily into bracket",
                "Easy to install",
            ],
            temperature=0.0,
        ),
    ),
    PresetProduct(
        id="heating-element",
        label="GE Dryer Heating Element",
        payload=GenerateRequest(
            title="GE WE11M23 Genuine OEM Heating Element Assembly for GE Electric Dryers",
            brand="GE",
            product_type="Heating Elements",
            part_number="WE11M23",
            specs_text="dimensions: 1.5 x 2.5 x 3.5 inches; weight: 1 pounds; quantity: 1",
            features=[
                "The GE Appliances WE11M23 Heating Element Assembly is a genuine OEM part engineered to exact specifications",
                "Replacement GE Appliances Dryer Heating Element Assembly generates the dryer's heat",
                "Includes the Heating Element and Element Housing",
            ],
            temperature=0.0,
        ),
    ),
    PresetProduct(
        id="range-filter",
        label="Range Aluminum Filter",
        payload=GenerateRequest(
            title="Filter Everything Replacement Range Filter Compatible With GE WB02X10651, GE WB02X8422, GE WB2X8422, G-8327; 11-3/4 x 12-7/8 x 3/32; 1-Pack",
            brand="Filter Everything",
            product_type="Range Hood Filters",
            material="Aluminum",
            specs_text="dimensions: 11-3/4 x 12-7/8 x 3/32 inches; quantity: 1-Pack",
            features=[
                "Compatible with GE WB02X10651, GE WB02X8422, GE WB2X8422, G-8327",
                "Dimensions measure 11-3/4 x 12-7/8 x 3/32",
                "Sold as a 1-Pack",
                "Proudly made in the USA near Cleveland, OH",
            ],
            temperature=0.0,
        ),
    ),
    PresetProduct(
        id="dual-fuel-range",
        label='Kucht 30" Dual Fuel Range',
        payload=GenerateRequest(
            title='Kucht KRD306F Professional 30" 4.2 cu. ft. Dual Fuel Range for Natural Gas, Stainless-Steel',
            brand="Kucht",
            product_type="Freestanding Ranges",
            model_number="KRD306F",
            material="Stainless Steel",
            color="Classic Silver",
            specs_text="dimensions: 28 x 30 x 36 inches; capacity: 4.2 Cubic Feet; voltage: 240 Volts; installation type: Free Standing; power source: Dual Fuel",
            features=[
                "Extra-large 4.2 cu. ft. electric convection oven with 5 rack configuration and large oven window",
                "4-burner gas cooktop with 18,000 BTU burner, 15,000 BTU dual burner with simmer, and two 12,000 BTU burners",
                "3,000-Watt base bake element, 850-Watt top bake element, and 3,500-Watt top broiler",
            ],
            temperature=0.3,
        ),
    ),
]
