# Category and product exclusion screen

Use this screen for Amazon US direction discovery. It is a targeted first-pass filter, not a claim that an entire department is unviable. Match the buyer intent, returned subcategory, and actual product form. Never reject solely from an Amazon primary-category label.

## Saturated subcategory examples

Default-exclude a direction when it is an undifferentiated, standard version of one of these high-density segments. Keep it eligible when research shows a specific underserved use, materially different design or construction, or a distinct buyer group; record the evidence rather than assuming differentiation.

- Home and kitchen: generic storage bins/organizers, basic kitchen gadgets, ordinary mass-market decor, and generic rugs with no clear design, material, construction, or size distinction.
- Beauty and personal care: commodity makeup brushes/sponges, basic nail tools, and undifferentiated skincare tools.
- Phone/electronics accessories: generic phone cases, charging cables, basic stands, and commodity earbuds.
- Toys and games: undifferentiated commodity toys or generic versions of established games; treat children's safety compliance separately below.
- Pet supplies: generic leashes, beds, grooming brushes, and basic bowls/water dispensers.
- Sports and outdoors: generic yoga accessories, basic fitness accessories, commodity camping add-ons, and undifferentiated golf accessories.
- Automotive: generic organizers, phone mounts, cleaning accessories, and decorative add-ons without vehicle-fit differentiation.
- Apparel: basic commodity garments and accessories with no clear material, fit, use-case, or design edge; account for sizing and return risk.

These are research priorities, not blanket department bans. Do not extend an example to all rugs, all pet products, all kitchen products, all toys, or every product listed under a broad department.

## Default hard exclusions for complex product forms

Exclude these from the initial direction pool unless the user explicitly asks to research them and has a credible compliance and fulfillment path:

- Human or animal drugs; supplements marketed with health, treatment, or prevention claims; and medical devices intended to diagnose, monitor, treat, or prevent a condition.
- Products making pesticide, insect-killing, rodent-control, antimicrobial, disinfecting, or disease-prevention claims. Check EPA/FIFRA classification before treating a product as an ordinary household item.
- Liquids, gels, creams, powders, aerosols, pressurized products, or chemical mixtures when composition, transport classification, leakage controls, or required documentation is unknown.
- Flammable, corrosive, reactive, toxic, or otherwise dangerous goods; products likely to require dangerous-goods review, SDS, special packaging, or restricted FBA handling.
- Battery-powered or wireless/RF products when the user has not opted into electronics and the required battery, transport, or FCC documentation is not confirmed.
- Products designed primarily for children age 12 or younger, toys, infant/toddler goods, and child-safety products when required testing, tracking labels, and Children's Product Certificate (CPC) cannot be confirmed.
- Products whose intended use or claims may trigger FDA, CPSC, FCC, EPA, or other product-specific requirements when classification and documents are unresolved.

Do not infer that every liquid is hazardous, every cosmetic needs FDA premarket approval, or every electrical item requires a particular certification. Use the product's ingredients, claims, function, age grading, and construction. If classification is unclear, mark `REVIEW — 合规/危险品分类待核实` and state the exact missing evidence; do not present it as a confirmed violation.

## Apply the screen and record results

1. Resolve the most specific returned subcategory and product form available. Do not map it upward to a primary category for exclusion.
2. Exclude an undifferentiated saturated subcategory only when it matches one of the examples above and no clear differentiation or unmet buyer need is evidenced.
3. Exclude listed complex products by default at the direction stage. If a result is ambiguous, keep it visible as `REVIEW`, not as a pass or confirmed violation.
4. Mark a filtered direction `NOT_ELIGIBLE — 排除规则命中`, state the exact subcategory/product-form trigger, and do not count it toward the requested qualified-direction quantity.
5. Run the first-three-page three-month new-product-count gate and required price guard only on eligible directions. The exclusion screen does not relax or replace either gate.
6. For final ASIN selection, confirm restrictions and documentation in Seller Central and with the applicable regulator or a qualified compliance provider. Amazon category, ASIN, dangerous-goods, and documentation requirements can vary by item and change over time.
