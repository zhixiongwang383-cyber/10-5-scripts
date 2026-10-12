# Category and product exclusion screen

Use this screen for Amazon US product selection. It is a targeted first-pass filter, not a claim that an entire department is unviable. Match the buyer intent, returned subcategory, and actual product form. Never fail an ASIN solely from its Amazon primary-category label.

## Saturated subcategory examples

Default-fail an undifferentiated, standard version of one of these high-density segments. Keep it eligible when there is evidence of a specific underserved use, materially different design or construction, or distinct buyer group. State the evidence; do not assume differentiation.

- Home and kitchen: generic storage bins/organizers, basic kitchen gadgets, ordinary mass-market decor, and generic rugs with no clear design, material, construction, or size distinction.
- Beauty and personal care: commodity makeup brushes/sponges, basic nail tools, and undifferentiated skincare tools.
- Phone/electronics accessories: generic phone cases, charging cables, basic stands, and commodity earbuds.
- Toys and games: undifferentiated commodity toys or generic versions of established games; assess children's safety compliance separately below.
- Pet supplies: generic leashes, beds, grooming brushes, and basic bowls/water dispensers.
- Sports and outdoors: generic yoga accessories, basic fitness accessories, commodity camping add-ons, and undifferentiated golf accessories.
- Automotive: generic organizers, phone mounts, cleaning accessories, and decorative add-ons without vehicle-fit differentiation.
- Apparel: basic commodity garments and accessories with no clear material, fit, use-case, or design edge; account for sizing and return risk.

These are subcategory signals, not blanket department bans. Do not extend an example to all rugs, all pet products, all kitchen products, all toys, or every product under a broad department.

## Default hard exclusions for complex product forms

Fail the initial ASIN screen for these unless the user explicitly asks to consider them and a credible compliance and fulfillment path is documented:

- Human or animal drugs; supplements marketed with health, treatment, or prevention claims; and medical devices intended to diagnose, monitor, treat, or prevent a condition.
- Products making pesticide, insect-killing, rodent-control, antimicrobial, disinfecting, or disease-prevention claims. Verify EPA/FIFRA classification before treating these as ordinary household goods.
- Liquids, gels, creams, powders, aerosols, pressurized products, or chemical mixtures when composition, transport classification, leakage controls, or required documentation is unknown.
- Flammable, corrosive, reactive, toxic, or otherwise dangerous goods; products likely to require dangerous-goods review, SDS, special packaging, or restricted FBA handling.
- Battery-powered or wireless/RF products when the user has not opted into electronics and the required battery, transport, or FCC documentation is not confirmed.
- Products designed primarily for children age 12 or younger, toys, infant/toddler goods, and child-safety products when required testing, tracking labels, and Children's Product Certificate (CPC) cannot be confirmed.
- Products whose intended use or claims may trigger FDA, CPSC, FCC, EPA, or other product-specific requirements when classification and documents are unresolved.

Do not infer that every liquid is hazardous, every cosmetic needs FDA premarket approval, or every electrical item requires a particular certification. Use ingredients, claims, function, age grading, and construction. If classification is unclear, mark `REVIEW — 合规/危险品分类待核实` and list the missing evidence; do not claim a confirmed violation.

## Apply the screen to each ASIN

1. Resolve and record the most specific returned subcategory and actual product form; do not map upward to a primary category for exclusion.
2. Fail an undifferentiated saturated subcategory only when it matches an example above and no clear differentiation or unmet buyer need is evidenced. Record the exact subcategory and competitive signal.
3. Fail listed complex product forms by default. If the classification, claims, or documents are ambiguous, use `REVIEW` rather than assuming pass or violation.
4. Use `FAIL` for a confirmed list match; use `REVIEW` when confirmation requires a missing classification or compliance document. Record the exact trigger and stop deeper fee/margin calls for `FAIL` rows.
5. Do not reject solely because the primary category is Home & Kitchen, Beauty & Personal Care, Pet Supplies, Sports & Outdoors, Toys & Games, Clothing, Grocery, Health & Household, Electronics, or another broad department.
6. Confirm item-specific restrictions in Seller Central before listing. Requirements may vary by ASIN and change over time; use the relevant regulator or a qualified compliance provider for unresolved classification.
