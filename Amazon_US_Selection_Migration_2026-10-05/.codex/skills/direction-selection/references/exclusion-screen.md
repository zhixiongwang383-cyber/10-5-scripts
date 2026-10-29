# Category and product exclusion screen

Use this screen for Amazon US direction discovery. It is a targeted first-pass filter, not a claim that an entire department is unviable. Match the buyer intent, returned subcategory, and actual product form. Never reject solely from an Amazon primary-category label.

## Saturated subcategory examples

Default-exclude a direction when it is an undifferentiated, standard version of one of these high-density segments. Keep it eligible when research shows a specific underserved use, materially different design or construction, or a distinct buyer group; record the evidence rather than assuming differentiation.

- Home and kitchen: generic storage bins/organizers, basic kitchen gadgets, ordinary mass-market decor, and generic rugs with no clear design, material, construction, or size distinction.
- Beauty and personal care: commodity makeup brushes/sponges, basic nail tools, and undifferentiated skincare tools.
- Other electronics accessories: generic charging cables, basic stands, and commodity earbuds. Phones and phone-related accessories are covered by the mandatory exclusion below, with no differentiation exception.
- Toys and games: undifferentiated commodity toys or generic versions of established games; treat children's safety compliance separately below.
- Pet supplies: generic leashes, beds, grooming brushes, and basic bowls/water dispensers.
- Sports and outdoors: generic yoga accessories, basic fitness accessories, commodity camping add-ons, and undifferentiated golf accessories.
- Automotive: generic organizers, cleaning accessories, and decorative add-ons without vehicle-fit differentiation. All phone mounts remain subject to the mandatory phone exclusion regardless of vehicle fit.
- Apparel: basic commodity garments and accessories with no clear material, fit, use-case, or design edge; account for sizing and return risk.

These are research priorities, not blanket department bans. Do not extend an example to all rugs, all pet products, all kitchen products, all toys, or every product listed under a broad department.

## Mandatory exclusion: clearly seasonal, holiday-specific, and year-bound directions

Apply this screen immediately when a source keyword and specific product form become available, before the new-product gate, price/review sampling, or trend requests. Exclude directions whose primary purchase purpose is an obvious season, a fixed seasonal holiday, or a specified calendar year. Examples include summer-specific or winter-specific goods, Christmas and Halloween decorations/costumes, and dated annual calendars/planners. Match both Chinese and English intent, including 夏季、冬季、圣诞节、万圣节, summer, winter, Christmas, Halloween, and equivalent explicit seasonal or holiday uses.

Decide from the returned buyer intent and actual product use. A generic gift, birthday/wedding product, outdoor item, color name, incidental marketing adjective, or model number is not automatically seasonal or year-bound. Do not exclude an entire primary category or ordinary year-round form from one token alone. Do not remove the seasonal wording and recycle the same seasonal direction as a generic candidate.

Use the keyword/category/product-form evidence already returned; do not spend a separate API call on a seasonality report for an obvious exclusion. Record `NOT_ELIGIBLE — 明显季节性/节日/年份方向` with the trigger, then skip further candidate-specific calls and do not count the direction toward the requested total.

For candidates that survive the keyword and P1 gates, the mandatory V5.0 monthly keyword-trend response also provides context for less obvious seasonality. Reuse that same response for growth and seasonal context; do not request a second dataset solely for seasonality. A missing seasonal term does not prove year-round demand. If the candidate stops before trend or its history is insufficient, record that hidden seasonality was not established rather than claiming it was cleared.

## Mandatory exclusion: phones, smartwatches, and their accessories

Strictly exclude phones and all accessories whose buyer intent, compatibility, or primary use relates to a mobile phone, regardless of novelty, new-product share, price, design differentiation, or specific model fit. This includes phone cases and covers; screen/privacy/matte/back films and protectors; camera/lens protectors; speaker and charging-port dust covers/plugs; phone straps, lanyards, grips, rings, stands and mounts (including vehicle mounts); phone charging/data cables, chargers, power accessories; replacement/repair parts and kits; and bundles containing these items.

Match Chinese and English intent, including 手机、智能手机、手机配件, phone, smartphone, cellphone/cell phone, iPhone, and phone-model references from brands such as Samsung Galaxy, Google Pixel, Motorola, OnePlus, and Xiaomi. A brand word alone is insufficient: distinguish phones from unrelated camera, computer, or other products.

Also strictly exclude smartwatches and all smartwatch-related accessories: cases, bumpers, screen/privacy protectors, bands/straps, buckles/adapters, chargers, docks, stands, keychain cases, replacement/repair parts, and bundles. Match 智能手表、智能手表配件, smartwatch/smart watch, Apple Watch, Galaxy Watch, Pixel Watch, and other smartwatch model references. Model, size, generation, and design differences provide no exception.

Exclude ambiguous directions with mixed phone/smartwatch and other-product intent rather than counting them toward the qualified total. Record `NOT_ELIGIBLE — 手机/智能手表及相关配件硬性禁用` and the trigger; do not run the new-product gate or use a differentiation exception to rescue them.

## Mandatory exclusion: private customization and traditional apparel

Strictly exclude directions whose primary offer is a made-to-order or buyer-personalized product, including custom names, monograms, photos, dates, selectable text, or one-off dimensions. Also strictly exclude traditional apparel products such as ordinary shirts, dresses, pants, coats, underwear, footwear, and culturally traditional garments sold as clothing. These directions are not rescued by a high new-product share or a niche theme. Record `NOT_ELIGIBLE — 私人定制产品或传统服装产品硬性禁用` with the matched product form and skip all candidate-specific metric calls.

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
5. Run the V5.0 required gates only on eligible directions. The exclusion screen does not relax or replace any new-product, sales, price, rating-competition, or trend requirement.
6. For final ASIN selection, confirm restrictions and documentation in Seller Central and with the applicable regulator or a qualified compliance provider. Amazon category, ASIN, dangerous-goods, and documentation requirements can vary by item and change over time.
