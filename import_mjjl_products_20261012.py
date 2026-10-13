import json
import re
from copy import copy
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.formula.translate import Translator

WORKBOOK = Path(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx')
SHEET = '产品库_ASIN模板'
NOW = datetime(2026, 10, 12, 12, 0, 0)
SOURCE_STAMP = 'MJJL接口 | 2026-10-12'
DATA = json.loads(r'''[
  {
    "asin": "B0G6KMXDKH",
    "keyword": "yarn spinner",
    "title": "Electric Yarn Winder, 10oz Large Capacity Auto Yarn Spinner",
    "price": 28.98,
    "units": 509,
    "fba": 5.91,
    "availableDate": 1768176000000,
    "weight": "1.63 pounds",
    "pkgWeight": "1.63 pounds",
    "dimension": "7 x 5 x 6 inches",
    "pkgDimensions": "7.5 x 6.5 x 5.6 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61-kSPoLvaL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H2916WPV",
    "keyword": "yarn bowl",
    "title": "Wooden Yarn Bowl with Lid for Knitting &amp; Crocheting",
    "price": 26.99,
    "units": 201,
    "fba": 6.31,
    "availableDate": 1784246400000,
    "weight": "1.5 pounds",
    "pkgWeight": "1.5 pounds",
    "dimension": "10.3 x 6 x 5.6 inches",
    "pkgDimensions": "10.3 x 5.9 x 5.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71gYlAXVT+L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0GK8PC5VW",
    "keyword": "chunky blanket loom",
    "title": "HEJIN 47&quot; Chunky Blanket Loom, Adjustable Size Loom for Chunky Blanket",
    "price": 30.99,
    "units": 891,
    "fba": 6.01,
    "availableDate": 1772582400000,
    "weight": "2.09 pounds",
    "pkgWeight": "2.09 pounds",
    "dimension": "16.5 x 3.9 x 4.1 inches",
    "pkgDimensions": "16.5 x 4.1 x 4 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/8116fdVZ-RL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FVS6WC7S",
    "keyword": "yarn holder",
    "title": "Caydo Wooden Yarn Holder for Knitting and Crocheting, Yarn Spinner Holder",
    "price": 22.99,
    "units": 452,
    "fba": 4.76,
    "availableDate": 1764633600000,
    "weight": "13.4 ounces",
    "pkgWeight": "0.84 pounds",
    "dimension": "11 x 6.8 x 1.4 inches",
    "pkgDimensions": "10.8 x 7 x 1.6 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71Gv1xGmN9L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FHQ6CPKS",
    "keyword": "halloween yard decorations",
    "title": "Halloween Yard Decorations: Orange Meteor Shower Lights for Outdoor Decor",
    "price": 22.49,
    "units": 462,
    "fba": 5.52,
    "availableDate": 1758067200000,
    "weight": "0.8 pounds",
    "pkgWeight": "0.82 pounds",
    "dimension": "13.5 x 2.8 x 2.8 inches",
    "pkgDimensions": "14.2 x 5 x 2.9 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/710PJwLN3wL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0C2PSHMVR",
    "keyword": "pine cones",
    "title": "Fall Centerpiece Table Decorations, 27.5'' L Assorted Artificial Pumpkins, Berries, Maple Leaves and Pine Cones, Harvest Table Candle Holder for Dinning Table, Fireplace Mantel (Candle Not Included)",
    "price": 39.99,
    "units": 841,
    "fba": 7.48,
    "availableDate": 1693785600000,
    "weight": "1.23 pounds",
    "pkgWeight": "1.23 pounds",
    "dimension": "27.5 x 10 x 6 inches",
    "pkgDimensions": "15.8 x 6.3 x 6.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71PudhMqAJL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0GS9QS8YC",
    "keyword": "crochet blocking board",
    "title": "OCPO HOME 15.5&quot; Foldable Crochet Blocking Board with Stainless Steel Pegs",
    "price": 35.99,
    "units": 182,
    "fba": 8.21,
    "availableDate": 1778889600000,
    "weight": "5.99 pounds",
    "pkgWeight": "6 pounds",
    "dimension": "15.5 x 15.5 x 0.7 inches",
    "pkgDimensions": "17.4 x 8.7 x 3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81bUm0+n3uL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B08X2G2KLP",
    "keyword": "blocking pins",
    "title": "LAMXD Knit Blocking Pins Kit - 25 Pcs Knit Blockers &amp; 100 T-pins Kit for Blocking Mats- Knit Blocking Combs for Blocking Knitting, Crochet, Lace or Needlework Projects, use for Knitting Mat",
    "price": 27.96,
    "units": 237,
    "fba": 4.76,
    "availableDate": 1616025600000,
    "weight": "0.75 pounds",
    "pkgWeight": "0.97 pounds",
    "dimension": "5.24 x 4.09 x 3.03 inches",
    "pkgDimensions": "5.2 x 4.1 x 3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51r4qWXYS6L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0CLY4Q1CM",
    "keyword": "artificial grass for dogs potty",
    "title": "LOOBANI 33.2in x 21in Replacement Artificial Grass for Dogs Potty Training",
    "price": 26.99,
    "units": 187,
    "fba": 6.18,
    "availableDate": 1702425600000,
    "weight": "1.1 pounds",
    "pkgWeight": "1.19 pounds",
    "dimension": "33.2 x 21 x 0.1 inches",
    "pkgDimensions": "11.2 x 9.3 x 3.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81geCovwvrL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0BVN9SVXW",
    "keyword": "magnetic note pad for fridge",
    "title": "CARDAMONOLY Grocery List Magnet Pad For Fridge - 6 x 9 Inches - 50 Tear Off Sheets - Minimalist Black and White Magnetic Note Pad For Fridge - Apartment Must Haves - Great as New Apartment Gifts",
    "price": 9.99,
    "units": 152,
    "fba": 2.75,
    "availableDate": 1683676800000,
    "weight": "6.7 ounces",
    "pkgWeight": "0.42 pounds",
    "dimension": "6 x 9 x 0.2 inches",
    "pkgDimensions": "9 x 5.9 x 0.3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61slYIlMT8L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HHDYXB74",
    "keyword": "fabric poke wreath diy kit",
    "title": "3D Fabric Poke Wreath DIY Kit for Adults No Sew Christmas Craft (Angel)",
    "price": 13.99,
    "units": 887,
    "fba": null,
    "availableDate": 1788739200000,
    "weight": null,
    "pkgWeight": null,
    "dimension": "12.6 x 12.6 x 2 inches",
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/810rIZsjFlL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HJ1GFM8W",
    "keyword": "beaded christmas tree kit",
    "title": "2027 Upgraded DIY Beaded Christmas Tree Kit with Lights, Handmade Mini Desk Xmas Bead Art, Create Your Own Sparkling Holiday Decoration, 3D Crystal Bead Christmas Tree Making Kit",
    "price": 24.88,
    "units": 918,
    "fba": null,
    "availableDate": 1788825600000,
    "weight": null,
    "pkgWeight": null,
    "dimension": "7.9 x 5.5 x 5.9 inches",
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/8145GBr7lJL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HFMHS5F6",
    "keyword": "stretch bowl covers",
    "title": "200Pcs Disposable Stretch Bowl Covers, 2026 New Elastic Food Storage Wraps",
    "price": 30.98,
    "units": 118,
    "fba": 5.22,
    "availableDate": 1787616000000,
    "weight": "0.22 pounds",
    "pkgWeight": "0.55 pounds",
    "dimension": null,
    "pkgDimensions": "8 x 6 x 3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81Dv3KX6FNL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HHRKGFHZ",
    "keyword": "camera rain cover",
    "title": "Backup Camera Rain Shield, Waterproof Rear View Camera Rain Cover，8PCS",
    "price": 19.99,
    "units": 70,
    "fba": null,
    "availableDate": 1788998400000,
    "weight": null,
    "pkgWeight": null,
    "dimension": "1.5 x 0.2 x 0.6 inches",
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/614rKVM6IPL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H4G7FS37",
    "keyword": "clear vinyl patio enclosure",
    "title": "Clear Tarps Heavy Duty Waterproof - with Grommets Small Tarp, 8x16ft Clear Vinyl Patio Enclosure Tarpaulin for Porch Cover Chicken Coop Covers for Winter Transparent Lonas",
    "price": 35.14,
    "units": 178,
    "fba": 6.02,
    "availableDate": 1783296000000,
    "weight": "2 pounds",
    "pkgWeight": "2 pounds",
    "dimension": null,
    "pkgDimensions": "8 x 6 x 5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81P+4qUhZjL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0GSDHP3XS",
    "keyword": "seese magnetic screw holder",
    "title": "Screwdriver Head Magnetic Ring, 2026 Upgraded Magnetizer Screw Removable Household Tool Magnetic Screw holder Universal Magnetizer for Hex Screwdrivers &amp; Power Bits (3Pcs Red)",
    "price": 23.98,
    "units": 572,
    "fba": null,
    "availableDate": 1774396800000,
    "weight": null,
    "pkgWeight": null,
    "dimension": null,
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71trfUqtpIL._AC_US200_.jpg",
    "match": "targeted-exact"
  },
  {
    "asin": "B0H2Q796ZQ",
    "keyword": "fall bulletin board decorations",
    "title": "54Pcs Fall Bulletin Board Decorations Set, Best Pumpkins in the Patch Bulletin Board Classroom Decor, Thanksgiving Pumpkin Leaves Paper Cutouts for School Office Door Wall Decor",
    "price": 12.99,
    "units": 897,
    "fba": 2.92,
    "availableDate": 1780876800000,
    "weight": "10.5 ounces",
    "pkgWeight": "0.66 pounds",
    "dimension": "47 x 47 x 0.2 inches",
    "pkgDimensions": "14.1 x 11 x 0.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/813KD75L34L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B09S5Y1VW1",
    "keyword": "air hose repair kit",
    "title": "TANYA HARDWARE 3/8&quot; Barb to 1/4&quot; NPT Male Air Hose Repair Kit Connectors",
    "price": 16.49,
    "units": 417,
    "fba": 3.54,
    "availableDate": 1646438400000,
    "weight": "0.15 pounds",
    "pkgWeight": "0.15 pounds",
    "dimension": "2.76 x 2.44 x 0.59 inches",
    "pkgDimensions": "2.8 x 2.4 x 0.6 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/715VQHqN7eL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FR937CKR",
    "keyword": "silicone freezer molds",
    "title": "1/2 Cup Silicone Freezer Molds with Lid, 4-Pack Silicone Freezer Trays for Soup, Sauce &amp; Broth – Meal Prep Containers, Large Ice Cube Tray, Oven &amp; Dishwasher Safe",
    "price": 38.99,
    "units": 878,
    "fba": 7.07,
    "availableDate": 1763683200000,
    "weight": "1.44 pounds",
    "pkgWeight": "3.06 pounds",
    "dimension": "11 x 5.6 x 2.8 inches",
    "pkgDimensions": "11.1 x 5.8 x 3.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71wNNLEj1ZL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HHF25XK6",
    "keyword": "suncatcher kit",
    "title": "Celwchx Christmas Pearl Diamond Painting Suncatcher Kit",
    "price": 13.98,
    "units": 889,
    "fba": 3.44,
    "availableDate": 1789689600000,
    "weight": "1.6 ounces",
    "pkgWeight": "0.1 pounds",
    "dimension": "0.1 x 0.1 x 0.1 inches",
    "pkgDimensions": "0.1 x 0.1 x 0.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/814yxXMPTOL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HDTF3B5J",
    "keyword": "kinusaiga patterns",
    "title": "WGOHNUAHA Premium No-Sew Kinusaiga Fabric Art Kit for Adults，Crab",
    "price": 16.48,
    "units": 260,
    "fba": 3.91,
    "availableDate": 1786492800000,
    "weight": "0.75 pounds",
    "pkgWeight": null,
    "dimension": null,
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81XrbKtxU4L._AC_US200_.jpg",
    "match": "targeted-exact"
  },
  {
    "asin": "B0HLL562LL",
    "keyword": "suncatcher puzzle",
    "title": "Acrylic Suncatcher Puzzle, Heart Stained Glass Acrylic Jigsaw Puzzle Suncatcher Window Hanging, Sun Catcher Puzzle Unique Pieces, Home Decor Gift for Women Mom L (A)",
    "price": 29.99,
    "units": 908,
    "fba": null,
    "availableDate": 1790726400000,
    "weight": null,
    "pkgWeight": null,
    "dimension": "8.9 x 8.9 x 0.1 inches",
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81kFiQcxEGL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HB8T77Q6",
    "keyword": "bee watering station",
    "title": "8 pcs Ceramic bee Watering Station for Garden Ceramic Mini Flower for Bees Blossoms for Water (8-Color Lotus Leaf Flower, 4.5cm)",
    "price": 22.99,
    "units": 203,
    "fba": 4.76,
    "availableDate": 1784851200000,
    "weight": "8.8 ounces",
    "pkgWeight": "0.55 pounds",
    "dimension": "6 x 2 x 5 inches",
    "pkgDimensions": "10.6 x 3.5 x 3.3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81qm1XUqpjL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B075JQS1Q5",
    "keyword": "microwave cover",
    "title": "Fit Meal Prep [1000 Pack] 8 x 10.75&quot; Wax Paper Sheets for Food, Interfolded Precut Deli Pop Up Grease-Proof Sandwich Paper Wraps, Waterproof for Lunch, Food Basket, Microwave Cover, BBQ",
    "price": 27.95,
    "units": 879,
    "fba": 7.38,
    "availableDate": 1506297600000,
    "weight": "3.43 pounds",
    "pkgWeight": "3.44 pounds",
    "dimension": "8 x 10.7 x 0.1 inches",
    "pkgDimensions": "8.4 x 6.4 x 4.9 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51ZbqmxFwbL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H4VBM4QK",
    "keyword": "screw covers",
    "title": "Hibbent 1 Pack Toilet Wax Ring Replacement Kit, Toilet Bolt Screw &amp; Covers",
    "price": 15.99,
    "units": 721,
    "fba": 4.76,
    "availableDate": 1787443200000,
    "weight": "13.3 ounces",
    "pkgWeight": "0.83 pounds",
    "dimension": "5.93 x 5.92 x 2.14 inches",
    "pkgDimensions": "5.9 x 5.9 x 2.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61bmLlc27+L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H1GZ5Z58",
    "keyword": "mini sewing kit",
    "title": "Knitgrip 50 Boxes Mini Sewing Kit, Small Travel Kit with Scissor, Blue",
    "price": 35.99,
    "units": 350,
    "fba": 6.31,
    "availableDate": 1778803200000,
    "weight": "2.46 pounds",
    "pkgWeight": "2.47 pounds",
    "dimension": "7.1 x 4.5 x 3.9 inches",
    "pkgDimensions": "7.2 x 4.7 x 3.9 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81pmZGskDYL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0G1SJZP44",
    "keyword": "monitor memo board",
    "title": "Monitor Memo Board with Removable Wooden Base Acrylic Portable Sticky Note Holder, I'm Not Like Regular Hr I m Cool Hr Acrylic Notes Sign, Office Desk Set Sticky Notes 100 Sheets",
    "price": 9.99,
    "units": 756,
    "fba": 2.52,
    "availableDate": 1767916800000,
    "weight": "0.31 pounds",
    "pkgWeight": "0.1 pounds",
    "dimension": "0.1 x 3.1 x 12.2 inches",
    "pkgDimensions": "12.2 x 3.1 x 0.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61QbTJXKCUL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0DCN3362C",
    "keyword": "bar mats for countertop",
    "title": "4 Pcs Black Bar Mats for Countertop, 18 x 12 Inch Rubber Coffee Bar Mat",
    "price": 29.99,
    "units": 773,
    "fba": null,
    "availableDate": 1725408000000,
    "weight": "2.56 kg",
    "pkgWeight": null,
    "dimension": "18\"L x 12\"W",
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71QnpR09k0L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H36TNVM4",
    "keyword": "purse charms for handbags",
    "title": "Bag Charm,Cute Purse Charms for Handbags,Bag Accessories Charms,Bag Chains,Handbag Charms",
    "price": 15.33,
    "units": 847,
    "fba": 3.44,
    "availableDate": 1781568000000,
    "weight": "1.6 ounces",
    "pkgWeight": "0.1 pounds",
    "dimension": "0.1 x 0.1 x 0.1 inches",
    "pkgDimensions": "1 x 1 x 0.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71LNXMQeTPL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0F2F3MC7X",
    "keyword": "googly eyes for crafts",
    "title": "Googly Eyes Stickers, Self Adhesive Wiggle Googly Eyes for Crafts, 8 Sheets 20mm Black White Wiggle Eye Small Size for DIY Doll Making Sewing Decoration, Easy Peel and Stick",
    "price": 6.99,
    "units": 55,
    "fba": 2.43,
    "availableDate": 1752796800000,
    "weight": "1.6 ounces",
    "pkgWeight": "0.1 pounds",
    "dimension": "0.1 x 0.1 x 0.1 inches",
    "pkgDimensions": "0.1 x 0.1 x 0.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71LqsIuWw+L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HHHYP7WT",
    "keyword": "backup camera rain shield",
    "title": "Rearview Camera Rain Guard, 2/4pcs Backup Camera Rain Shield，4Pcs",
    "price": 9.66,
    "units": 96,
    "fba": null,
    "availableDate": 1788480000000,
    "weight": null,
    "pkgWeight": null,
    "dimension": null,
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71pf6t0BqsL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H8NTCJWQ",
    "keyword": "flower arranging grid",
    "title": "Reusable Silicone Flower Arranging Grid, Stretch Silicone Flower Arranger &amp; Vase Holder Flower Arrangement Holder, Reusable Silicone Flower Arranging Grid",
    "price": 24.98,
    "units": 215,
    "fba": null,
    "availableDate": 1784160000000,
    "weight": null,
    "pkgWeight": null,
    "dimension": "3.2 x 0.7 x 3.2 inches",
    "pkgDimensions": "5 x 5 x 1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/618EnggE3JL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HCM2G2L2",
    "keyword": "titanium cutting board",
    "title": "2 Pack Titanium Cutting Board - 100% Pure Titanium Cutting Boards For Kitche, Double-sided food-grade Cutting Board For Cutting Meats, Fruits And Vegetables,SZ1",
    "price": 39.99,
    "units": 919,
    "fba": 7.79,
    "availableDate": 1787011200000,
    "weight": "4.71 pounds",
    "pkgWeight": "4.72 pounds",
    "dimension": "15 x 11 x 0.1 inches",
    "pkgDimensions": "15.8 x 11.2 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71g3HK6cBHL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0CRHCKG8M",
    "keyword": "cookie stamps for baking cookies",
    "title": "Concha Cutter Mexican Bread Mold With 3 Sizes Pig Cookie Cutter Set,Concha Stamp Two Sided Mold For Pan Dulce Mexicano Cortadora De Pan,Cookie Stamps for Baking Cookies",
    "price": 9.99,
    "units": 471,
    "fba": 3.24,
    "availableDate": 1707696000000,
    "weight": "0.33 pounds",
    "pkgWeight": "0.33 pounds",
    "dimension": "5 x 4.49 x 1.77 inches",
    "pkgDimensions": "5 x 4.5 x 1.8 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71XbAWWFfXL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0B7WPCWTQ",
    "keyword": "screw rivets",
    "title": "YORANYO 70Sets Chicago Screws Leather Rivets Assorted Screw Rivets Chicago Binding Screws for Decorate and Repair Leather Craft Belt Bag Shoes Purse Bookbinding (Black, M5*15,18,20,25)",
    "price": 14.99,
    "units": 601,
    "fba": 4.35,
    "availableDate": 1662422400000,
    "weight": "11.3 ounces",
    "pkgWeight": "0.71 pounds",
    "dimension": "0.4 x 0.4 x 1 inches",
    "pkgDimensions": "5.7 x 4.4 x 2.2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81IDMet2iDL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H9LQ6SFF",
    "keyword": "rice washing bowl",
    "title": "2-In-1 Rice Strainer,Multipurpose Rice Washing BowL (2 PCS WHITE)",
    "price": 19.99,
    "units": 105,
    "fba": 6.13,
    "availableDate": 1785801600000,
    "weight": "3.84 ounces",
    "pkgWeight": "0.24 pounds",
    "dimension": "0.1 x 0.1 x 0.1 inches",
    "pkgDimensions": "8.7 x 6.6 x 5.2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61xyfzq3uCL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HFWY5CD5",
    "keyword": "dog nose print kit",
    "title": "Dog Nose Print Kit, Pet Keepsake Frame with Air-Dry Clay for Dogs &amp; Cats",
    "price": 28.99,
    "units": 267,
    "fba": 4.09,
    "availableDate": 1787184000000,
    "weight": "1.15 pounds",
    "pkgWeight": "0.44 pounds",
    "dimension": "11.69 x 9.92 x 2.13 inches",
    "pkgDimensions": "4.7 x 4.7 x 1.2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61mN5WgF9fL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HFJDZZ1Z",
    "keyword": "sun visor extender for car",
    "title": "Sun Visor Extender for Car, Visor Extender Sun Blocker, Sun Visor Extension with Anti-Glare Lens Blocks UV &amp; Sunlight, Adjustable Car Sun Visor for Safe Driving (2 Pack)",
    "price": 35.09,
    "units": 410,
    "fba": 5.22,
    "availableDate": 1787097600000,
    "weight": "1.21 pounds",
    "pkgWeight": "1.21 pounds",
    "dimension": "13.5 x 6.1 x 0.1 inches",
    "pkgDimensions": "13.4 x 6.4 x 1.3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61H9BEDjtRL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HB4F1LSQ",
    "keyword": "turtle ramp",
    "title": "Adjustable Hanging Turtle Basking Platform with Turtle Ramp",
    "price": 22.99,
    "units": 59,
    "fba": 5.61,
    "availableDate": 1788739200000,
    "weight": "1 pounds",
    "pkgWeight": "1.21 pounds",
    "dimension": "17 x 9.8 x 10.8 inches",
    "pkgDimensions": "10.7 x 8.6 x 1.9 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81zAQauHBmL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FCF9QLWB",
    "keyword": "sports card cleaning kit",
    "title": "Trading Card Cleaning Kit, Scratch Repair for Boost Grading Score &amp; Restore Collectible Value | Safe for Trading, Sports Cards &amp; More | Sports Card Cleaning Kit for Surface Card Care",
    "price": 32.99,
    "units": 0,
    "fba": 4.35,
    "availableDate": 1751587200000,
    "weight": "0.19 pounds",
    "pkgWeight": "0.66 pounds",
    "dimension": "5 x 3 x 3 inches",
    "pkgDimensions": "7.7 x 4.3 x 2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/713VLUvzrHL._AC_US200_.jpg",
    "match": "targeted-exact"
  },
  {
    "asin": "B0F4DTRH86",
    "keyword": "turtle tank basking platforms",
    "title": "POPETPOP Turtle Tank Basking Platform Accessory Floating Island Design for Pet Turtles",
    "price": 14.69,
    "units": 0,
    "fba": 4.35,
    "availableDate": 1755734400000,
    "weight": "0.3 pounds",
    "pkgWeight": "0.31 pounds",
    "dimension": "5.9 x 4.33 x 3.14 inches",
    "pkgDimensions": "5.9 x 4.3 x 3.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51wEx3QpgQL._AC_US200_.jpg",
    "match": "targeted-exact"
  },
  {
    "asin": "B0CVWD2J4T",
    "keyword": "card repair tools",
    "title": "Card Repair Tool Transparent Card Press 4.92 X 4.13 X 1.37 in",
    "price": 12.09,
    "units": 21,
    "fba": 4.09,
    "availableDate": 1722816000000,
    "weight": "0.27 pounds",
    "pkgWeight": "0.28 pounds",
    "dimension": "4.9 x 4.9 x 4.9 inches",
    "pkgDimensions": "6 x 5 x 0.8 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61mW0vUNkuL._AC_US200_.jpg",
    "match": "targeted-exact"
  },
  {
    "asin": "B0GRJ53PMK",
    "keyword": "corner bread box",
    "title": "Brown Corner Bread Box,2 Tier Bamboo Bread Box for Kitchen Countertop",
    "price": 38.99,
    "units": 504,
    "fba": 8.39,
    "availableDate": 1779408000000,
    "weight": "7.06 pounds",
    "pkgWeight": "7.08 pounds",
    "dimension": "16.1 x 11.4 x 14.8 inches",
    "pkgDimensions": "16.3 x 13.2 x 4.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61RxbKi6A7L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0F3JFBSY8",
    "keyword": "cat window perch",
    "title": "Cat Window Perch Cordless, Glow in The Dark &amp; Stable Cat Beds- Breathable Window Hammock for Overlooking, Sunbathing and Climbing - Maximum Hold Up to 40lb(Grey)",
    "price": 33.99,
    "units": 571,
    "fba": 6.34,
    "availableDate": 1747008000000,
    "weight": "1.96 pounds",
    "pkgWeight": "2.54 pounds",
    "dimension": "21.3 x 14.6 x 8.3 inches",
    "pkgDimensions": "12.8 x 10.9 x 2.6 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81b89rgzhSL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H36F8ZW2",
    "keyword": "grommets for fabric",
    "title": "1/4 Inch Grommet Tool Kit 100 Sets - Grommet Eyelets Kit with Punch, Metal Grommets for Fabric, Leather, Canvas (Silver)",
    "price": 8.99,
    "units": 164,
    "fba": null,
    "availableDate": null,
    "weight": "5.6 ounces",
    "pkgWeight": null,
    "dimension": null,
    "pkgDimensions": null,
    "imageUrl": "https://m.media-amazon.com/images/I/51THuwYXqPL._SX200_SY200_CR,0,0,200,200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B00IMH7SJY",
    "keyword": "yogurt strainer",
    "title": "Euro Cuisine GY60 Greek Yogurt Maker with Ultra Fine Mesh Stainless Steel Strainer Basket, BPA Free, Patented Greek Yogurt Strainer, Ideal for Healthy Homemade Yogurt, Dips, and Desserts",
    "price": 39.99,
    "units": 555,
    "fba": 7.32,
    "availableDate": 1474502400000,
    "weight": "0.01 ounces",
    "pkgWeight": "1.63 pounds",
    "dimension": "10 x 10 x 5.2 inches",
    "pkgDimensions": "10.2 x 10.2 x 5.3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51TjUtByT1L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H9KF4MJG",
    "keyword": "anti vibration pads for washing machine",
    "title": "Anti Vibration Pads for Washing Machine, 8pcs",
    "price": 29.99,
    "units": 281,
    "fba": 5.22,
    "availableDate": 1787270400000,
    "weight": "1.2 pounds",
    "pkgWeight": "1.2 pounds",
    "dimension": null,
    "pkgDimensions": "4 x 4 x 4 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71t4-27faYL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FMFGZS14",
    "keyword": "travel vacuum bags with pump",
    "title": "Travel Vacuum Bags with Pump, 25L Large Capacity Vacuum Bags for Travel, IPX7 Waterproof, Travel Essentials Compression Bags for Luggage Backpack Suitcase Home Storage",
    "price": 37.99,
    "units": 197,
    "fba": 5.22,
    "availableDate": 1755734400000,
    "weight": "14.9 ounces",
    "pkgWeight": "0.93 pounds",
    "dimension": "13 x 8 x 3 inches",
    "pkgDimensions": "7.8 x 5.3 x 3.9 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61EPDUe1zvL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H71PQ8QQ",
    "keyword": "cat scratch furniture protector",
    "title": "Yoving Anti Cat Scratch Furniture Protector - 17&quot; x 196.8&quot;",
    "price": 26.99,
    "units": 966,
    "fba": 6.31,
    "availableDate": 1788739200000,
    "weight": "1.7 pounds",
    "pkgWeight": "1.7 pounds",
    "dimension": "196.9 x 16.9 x 2.4 inches",
    "pkgDimensions": "17.4 x 7.5 x 2.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81GklNzWVXL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B08FCKXHZ7",
    "keyword": "receipt spike",
    "title": "Vintage cast Iron Cash Register Receipt Spike Paperweight | Desk Receipt Holder | Restaurant Paper Holder | Check Spike | Spindle Rod Bill Holder | Note Spike for Office Home Restaurant",
    "price": 16.95,
    "units": 361,
    "fba": 3.57,
    "availableDate": 1597622400000,
    "weight": "5.9 ounces",
    "pkgWeight": "0.37 pounds",
    "dimension": "6.46 x 3.43 x 0.63 inches",
    "pkgDimensions": "6.5 x 3.4 x 0.6 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/714JNl6fOrL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HFS4QZSJ",
    "keyword": "shims",
    "title": "Wall Plate Spacer, Galvanized Metal Outlet Spacers for Electrical Box, Outlet Shims for Recessed or Loose Switches &amp; Receptacles, Electrical Device Leveling Plates for Wall Repair (30pcs)",
    "price": 32.97,
    "units": 864,
    "fba": 3.66,
    "availableDate": 1787702400000,
    "weight": "0.45 pounds",
    "pkgWeight": "0.45 pounds",
    "dimension": "4.9 x 3.4 x 0.7 inches",
    "pkgDimensions": "4.5 x 2.6 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61xiGCQPfuL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0DPFCD4G7",
    "keyword": "compression packing cubes",
    "title": "Gonex 4-Piece Compression Packing Cubes, Expandable Travel Organizers",
    "price": 22.99,
    "units": 941,
    "fba": 4.76,
    "availableDate": 1738713600000,
    "weight": "0.71 pounds",
    "pkgWeight": "0.71 pounds",
    "dimension": "17 x 13 x 3.5 inches",
    "pkgDimensions": "8 x 5 x 3.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71H5vbRxwmL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B07S8M3GJV",
    "keyword": "self watering globes",
    "title": "Self Watering Globes for Plants, 12cs Large Plant Automatic Watering Bulbs",
    "price": 23.99,
    "units": 828,
    "fba": 4.35,
    "availableDate": 1560470400000,
    "weight": "11.8 ounces",
    "pkgWeight": "0.62 pounds",
    "dimension": "15.7 x 4.7 x 0.2 inches",
    "pkgDimensions": "15.6 x 4.7 x 1.2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71CpMcIIAZS._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0CYQBR385",
    "keyword": "card centering grading tool",
    "title": "Sports Cards Grading Kit, Card Centering Grading Tool, Sports Trading Cards Measuring Tools, LED detail observation aids",
    "price": 24.99,
    "units": 84,
    "fba": 4.35,
    "availableDate": 1713139200000,
    "weight": "10.76 ounces",
    "pkgWeight": "0.67 pounds",
    "dimension": "8.58 x 4.88 x 1.77 inches",
    "pkgDimensions": "8.6 x 4.9 x 1.8 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/7184tAnzQuL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B08GVFHYX4",
    "keyword": "pee pad holder",
    "title": "Dog Pee Pad Holder - Fits Up to 24” x 24” Pee Pad - 2 Pack - Rose",
    "price": 29.99,
    "units": 973,
    "fba": 6.01,
    "availableDate": 1599609600000,
    "weight": "1.5 pounds",
    "pkgWeight": "1.5 pounds",
    "dimension": "24 x 24 x 0 inches",
    "pkgDimensions": "13.2 x 9.3 x 2.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81VdKVA8PYL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HG4VD84K",
    "keyword": "bath table",
    "title": "Pet Grooming Hammock with Stand, Foldable Dog Bath Table，Black",
    "price": 26.98,
    "units": 261,
    "fba": null,
    "availableDate": 1787529600000,
    "weight": null,
    "pkgWeight": null,
    "dimension": null,
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71GxKSvKFGL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FMJX492M",
    "keyword": "cast iron trivet",
    "title": "9.6 x 6.3 Inch Cast Iron Trivet Set, Large Metal Trivets for Hot Dishes Pots Pans Decorative Kitchen Trivets, Heat-Resistant Trivet Mats for Quartz Countertops, Green Kitchen Accessories",
    "price": 27.99,
    "units": 221,
    "fba": 4.76,
    "availableDate": 1758326400000,
    "weight": "0.317 ounces",
    "pkgWeight": "0.02 pounds",
    "dimension": "9.6 x 6.3 x 0.7 inches",
    "pkgDimensions": "10.4 x 8 x 1.3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71cKLUX7vAL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0CKRXBHBH",
    "keyword": "faucet mat",
    "title": "Kitchen Sink Splash Guard, 20IN Longer Silicone Faucet Guard &amp; Draining Mat, Bathroom and Kitchen Sink Organizer, Sink Faucet Mat Water Splash Guard Behind Faucet Accessories Gadget, 20” x 5.5”, White",
    "price": 16.99,
    "units": 986,
    "fba": 4.05,
    "availableDate": 1730764800000,
    "weight": "7.8 ounces",
    "pkgWeight": "0.49 pounds",
    "dimension": "20 x 5.5 x 0.7 inches",
    "pkgDimensions": "10.3 x 5.8 x 1.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71xTiOfDWSL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0F63FSJR9",
    "keyword": "quilt squares",
    "title": "Fanfanwin 38 Sets Prayer Quilt Squares with Crosses, Classic, Brown",
    "price": 14.75,
    "units": 814,
    "fba": 3.52,
    "availableDate": 1747267200000,
    "weight": "4.2 ounces",
    "pkgWeight": "0.26 pounds",
    "dimension": "41 x 14 x 0 inches",
    "pkgDimensions": "8.4 x 5.6 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81fHZ4zWqDL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H677NLVZ",
    "keyword": "silicone sink splash guard",
    "title": "Gosmol Faucet Mat for Kitchen Sink - High Back Silicone Sink Splash Guard",
    "price": 29.99,
    "units": 827,
    "fba": 4.76,
    "availableDate": 1784160000000,
    "weight": "10.4 ounces",
    "pkgWeight": "0.65 pounds",
    "dimension": null,
    "pkgDimensions": "9.8 x 3.5 x 3.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81QaY2zfkQL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0DCKB2V66",
    "keyword": "grease fitting cleaning tool",
    "title": "Grease Fitting Cleaning Tool -Grease Zerk Cleaner, Zerk Fitting Cleaning Tool, Remove Old Dried Grease from Fittings, Pins, Shafts, Bushings, and Joints (Green)",
    "price": 38.96,
    "units": 692,
    "fba": 4.35,
    "availableDate": 1724112000000,
    "weight": "10.5 ounces",
    "pkgWeight": "0.66 pounds",
    "dimension": "7.2 x 1.26 x 1.18 inches",
    "pkgDimensions": "7.2 x 1.3 x 1.2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51VBDqbvCbL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0GYRCZV4M",
    "keyword": "car dent puller",
    "title": "3 Pack Car Dent Puller Kit - 2026 Upgrade Dent Remover Tool for Car",
    "price": 17.99,
    "units": 629,
    "fba": 3.44,
    "availableDate": 1780790400000,
    "weight": "0.035 ounces",
    "pkgWeight": "0 pounds",
    "dimension": "0.04 x 0.04 x 0.04 inches",
    "pkgDimensions": "0 x 0 x 0 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71xHJWLMCnL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0CPYMCZMJ",
    "keyword": "mending plates for wood",
    "title": "4 Pcs Straight Brackets 8 Inch Flat Brace Stainless Steel Straight Mending Plates for Wood, Heavy Duty Repair Fixing Joining Brackets with Screws",
    "price": 9.99,
    "units": 259,
    "fba": 2.87,
    "availableDate": 1705017600000,
    "weight": "0.57 pounds",
    "pkgWeight": "0.57 pounds",
    "dimension": "8 x 0.8 x 0.1 inches",
    "pkgDimensions": "9.6 x 1.5 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61VB61yvbLL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0GWR6S16N",
    "keyword": "aquarium lid clips",
    "title": "NestBasics 12pcs Transparent Aquarium Lid Clips,Rimless Fish Tank Glass Cover top Support,Aquarium Hood Holder, Aquarium top Clips,fit 11-12mm Thickness Glass(Transparent, 12pcs 11-12mm Clips)",
    "price": 9.99,
    "units": 226,
    "fba": 3.24,
    "availableDate": 1782345600000,
    "weight": "4.66 ounces",
    "pkgWeight": "0.29 pounds",
    "dimension": "6.89 x 2.68 x 1.81 inches",
    "pkgDimensions": "6.9 x 2.7 x 1.8 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71pR0u2CtSL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FWXVTKKV",
    "keyword": "diamond painting accessories",
    "title": "VANSUNS Diamond Painting Storage Containers Kits, Thickened Waterproof Portable Bead Storage Boxes for Diamond Painting Accessories and Tools, 160 Square Bottles",
    "price": 34.99,
    "units": 707,
    "fba": 7.55,
    "availableDate": 1764892800000,
    "weight": "2.38 pounds",
    "pkgWeight": "2.38 pounds",
    "dimension": "12.6 x 8.7 x 4.1 inches",
    "pkgDimensions": "12.4 x 8.9 x 5.1 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/91c0+qnPaoL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H1WXVTHL",
    "keyword": "egg crate aquarium",
    "title": "Okllen 12 PCS Egg Crate, Aquarium Divider with 6 Board Clips",
    "price": 17.99,
    "units": 30,
    "fba": 7.55,
    "availableDate": 1785715200000,
    "weight": "8.82 pounds",
    "pkgWeight": "3 pounds",
    "dimension": "30 x 20 x 6 inches",
    "pkgDimensions": "13.1 x 12.2 x 3.5 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71QEwyJTxCL._AC_US200_.jpg",
    "match": "competitor-exact"
  },
  {
    "asin": "B0H943437R",
    "keyword": "aquarium breeder box",
    "title": "Aquarium Breeder Box for Fish Tank, 316 Stainless Mesh Fry Nursery",
    "price": 21.98,
    "units": 204,
    "fba": 5.76,
    "availableDate": 1787529600000,
    "weight": "0.6 pounds",
    "pkgWeight": "0.82 pounds",
    "dimension": "5 x 5 x 5.5 inches",
    "pkgDimensions": "6.4 x 5.9 x 5.8 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/812w+moaK+L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0HJVWPKTZ",
    "keyword": "wood expansion screws for door hinges",
    "title": "6×14mm Wood Expansion Screws, Door Hinge Repair Kits，Silver：50",
    "price": 22.98,
    "units": 19,
    "fba": null,
    "availableDate": 1789948800000,
    "weight": null,
    "pkgWeight": null,
    "dimension": "1 x 1 x 0.1 inches",
    "pkgDimensions": null,
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51oldjtu0wL._AC_US200_.jpg",
    "match": "targeted-exact"
  },
  {
    "asin": "B0DYJMXVH8",
    "keyword": "petal nuts with screws",
    "title": "70Pcs M4 M5 M6 M8 Insert Nuts Petal Nuts with Screws, Galvanised Carbon Steel Expansion Screw Petal Nut for Iron Skin Plate, Aluminium Alloy Frame",
    "price": 16.99,
    "units": 17,
    "fba": 4.35,
    "availableDate": 1747008000000,
    "weight": "1.25 pounds",
    "pkgWeight": "0.2 pounds",
    "dimension": "6 x 6 x 9.8 inches",
    "pkgDimensions": "10 x 5 x 2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51z6I1+mDCL._AC_US200_.jpg",
    "match": "competitor-exact"
  },
  {
    "asin": "B0HDPBFTKM",
    "keyword": "jack nut kit",
    "title": "Pedal Expanding Jack Nut Kit with Screws Button Rivet Locking",
    "price": 18.88,
    "units": 244,
    "fba": 3.86,
    "availableDate": 1786579200000,
    "weight": "0.423 ounces",
    "pkgWeight": "0.03 pounds",
    "dimension": "3.5 x 1.2 x 1.6 inches",
    "pkgDimensions": "3.5 x 1.6 x 1.2 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81M1F60mzOL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0H9SJ4GZG",
    "keyword": "expansion anchors",
    "title": "100PCS 6x14mm Short Expansion Anchors, Screws Set for Cabinet Hinge Repair",
    "price": 15.99,
    "units": 422,
    "fba": 3.57,
    "availableDate": 1785024000000,
    "weight": "5.6 ounces",
    "pkgWeight": "0.35 pounds",
    "dimension": "0.6 x 0.2 x 0.2 inches",
    "pkgDimensions": "5.7 x 3.1 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/81hXwhSnkuL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0FZJGFBMG",
    "keyword": "bolt size finder",
    "title": "56 Thread Checker, VEXTHYX 30 Standard and 26 Metric nut and Bolt Thread Gauge, SAE &amp; Metric Bolt Size Finder for Bolt Gauge Measuring, wall-mountable Bolt Thread identifier Tool with Inch &amp; CM Ruler",
    "price": 29.99,
    "units": 436,
    "fba": 5.76,
    "availableDate": 1766707200000,
    "weight": "1.54 pounds",
    "pkgWeight": "1.54 pounds",
    "dimension": "13.31 x 6.61 x 0.71 inches",
    "pkgDimensions": "13.3 x 5.9 x 0.8 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/812s5YGf3bL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0GY7YGWP8",
    "keyword": "rubber spacers",
    "title": "8Pcs Rubber Spacers, 2'' OD x 0.5'' ID x 1'' Thickness Black Round",
    "price": 22.99,
    "units": 461,
    "fba": 5.76,
    "availableDate": 1776902400000,
    "weight": "1.62 pounds",
    "pkgWeight": "1.62 pounds",
    "dimension": "3.03 x 2.8 x 0.55 inches",
    "pkgDimensions": "3 x 2.8 x 0.6 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/51+r3lokd9L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0CSX4NX7R",
    "keyword": "m3 screw kit",
    "title": "420pcs M3 Screw Kit, Premium M3 Bolts for 3D Printing, Hex Socket Head Cap Screw Assortment with Nuts and Washers, M3 x 6mm /8mm /10mm /12mm /16mm /20mm /25mm (Black)",
    "price": 12.99,
    "units": 131,
    "fba": 3.66,
    "availableDate": 1709510400000,
    "weight": "0.5 pounds",
    "pkgWeight": "0.51 pounds",
    "dimension": "5 x 3.5 x 0.7 inches",
    "pkgDimensions": "4.5 x 3.6 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/716CXcFsAEL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0DGG7K6DP",
    "keyword": "cam locks for furniture",
    "title": "Cam Locks for Furniture 50 PCs, 15 x 9.5 mm Furniture Cam Lock Fasteners Compitable with IKEA Hardware Parts, Eccentric Wheels Repair Spare Parts Nut &amp; Bolt Assortment Sets",
    "price": 16.99,
    "units": 323,
    "fba": 3.66,
    "availableDate": 1762214400000,
    "weight": "6.4 ounces",
    "pkgWeight": "0.4 pounds",
    "dimension": "4.7 x 2.2 x 0.6 inches",
    "pkgDimensions": "4.8 x 3.4 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71RKYLscnQL._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0D8P5BQMF",
    "keyword": "quick release pin",
    "title": "4 Pack T Handle Quick Release Pin 3/8 Inch Diameter,304 Stainless Steel Ball Locking Pin with Push Button Lanyard Usable Length 1.57&quot;(9.5mm x 40mm)",
    "price": 26.99,
    "units": 434,
    "fba": 3.66,
    "availableDate": 1726963200000,
    "weight": "0.5 pounds",
    "pkgWeight": "0.5 pounds",
    "dimension": "1.6 x 2 x 3.3 inches",
    "pkgDimensions": "4.7 x 3.1 x 0.7 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/61VXJUbip1L._AC_US200_.jpg",
    "match": "exact"
  },
  {
    "asin": "B0DHFXF7QV",
    "keyword": "heavy duty cardboard sheets",
    "title": "24 Pcs Gray chipboard Sheets 8.5 x 11, 80PT Heavy Duty Cardboard Sheets",
    "price": 16.99,
    "units": 70,
    "fba": 7.32,
    "availableDate": 1731542400000,
    "weight": "3.86 pounds",
    "pkgWeight": "3.86 pounds",
    "dimension": "11 x 8.5 x 0.2 inches",
    "pkgDimensions": "11.5 x 10.6 x 2.3 inches",
    "imageUrl": "https://images-na.ssl-images-amazon.com/images/I/71QKtI0TjiL._AC_US200_.jpg",
    "match": "exact"
  }
]''')

def parse_num(text):
    if text is None:
        return None
    s = str(text).lower().replace('×', 'x').replace('"', '')
    m = re.search(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)', s)
    return float(m.group(0)) if m else None

def parse_weight_kg(text):
    if not text:
        return None
    s = str(text).lower()
    n = parse_num(s)
    if n is None:
        return None
    if 'kg' in s:
        return n
    if 'ounce' in s or re.search(r'\boz\b', s):
        return n * 0.028349523125
    if 'pound' in s or re.search(r'\blb\b', s):
        return n * 0.45359237
    return None

def parse_dims_cm(text):
    if not text:
        return None
    s = str(text).lower().replace('×', 'x').replace('"', '')
    vals = re.findall(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)', s)
    if len(vals) < 3:
        return None
    return [float(v) * 2.54 for v in vals[:3]]

def age_months(ts):
    if not ts:
        return None
    try:
        dt = datetime.fromtimestamp(float(ts) / 1000.0, tz=timezone.utc).replace(tzinfo=None)
    except Exception:
        return None
    age = (NOW - dt).days / 30.44
    return round(age, 2) if age >= 0 else 0.0

def screen_row(item):
    price, units, fba = item.get('price'), item.get('units'), item.get('fba')
    actual_kg = parse_weight_kg(item.get('pkgWeight') or item.get('weight'))
    dims = parse_dims_cm(item.get('pkgDimensions') or item.get('dimension'))
    chargeable = actual_kg
    if dims:
        chargeable = max(actual_kg or 0.0, dims[0] * dims[1] * dims[2] / 6000.0)
    first_mile = chargeable * 15.0 / 6.7 if chargeable is not None else None
    margin = None
    if isinstance(price, (int, float)) and price > 0 and isinstance(fba, (int, float)) and first_mile is not None:
        margin = 1 - fba / price - 0.15 - 0.08 - first_mile / price
    hard_fail = not (isinstance(price, (int, float)) and 5 <= price <= 40)
    hard_fail = hard_fail or not (isinstance(units, (int, float)) and 51 <= units <= 999)
    hard_fail = hard_fail or (margin is not None and margin <= 0.40)
    missing = fba is None or actual_kg is None
    status = '不通过' if hard_fail else '待复核'
    reason = ('MJJL筛选通过候选，采购价/采购链接待询价' if status == '待复核' else 'MJJL硬门槛未通过，采购价/采购链接待询价')
    if missing:
        reason += '；缺少FBA或包装重量，需补齐'
    return {'status': status, 'margin': round(margin, 4) if margin is not None else None,
            'age': age_months(item.get('availableDate')), 'dims': dims,
            'weight_kg': actual_kg, 'reason': reason}

def copy_row_style(ws, src_row, dst_row):
    if ws.row_dimensions[src_row].height is not None:
        ws.row_dimensions[dst_row].height = ws.row_dimensions[src_row].height
    for col in range(1, ws.max_column + 1):
        src, dst = ws.cell(src_row, col), ws.cell(dst_row, col)
        if src.has_style:
            dst._style = copy(src._style)
        dst.number_format = src.number_format
        dst.alignment = copy(src.alignment)
        dst.protection = copy(src.protection)

def main():
    wb = load_workbook(WORKBOOK)
    ws = wb[SHEET]
    existing = {}
    for r in range(7, ws.max_row + 1):
        val = ws.cell(r, 2).value
        if val:
            existing[str(val).strip().upper()] = r
    candidates, skipped_existing = [], []
    for item in DATA:
        asin = str(item['asin']).strip().upper()
        if asin in existing:
            skipped_existing.append((asin, existing[asin]))
        else:
            candidates.append(item)
            existing[asin] = None
    start_row = ws.max_row + 1
    serials = [ws.cell(r, 1).value for r in range(7, ws.max_row + 1)]
    nums = [int(v) for v in serials if isinstance(v, (int, float))]
    next_serial = max(nums or [0]) + 1
    template_row = ws.max_row if ws.max_row >= 7 else 7
    for i, item in enumerate(candidates):
        r = start_row + i
        copy_row_style(ws, template_row, r)
        s = screen_row(item)
        dims = s['dims']
        vals = {
            1: next_serial + i, 2: item['asin'], 3: item.get('title') or '',
            4: item.get('keyword') or '', 5: item.get('keyword') or '',
            6: f"https://www.amazon.com/dp/{item['asin']}", 7: '暂无主图',
            8: item.get('imageUrl') or '', 9: item.get('price'), 10: item.get('units'),
            11: s['age'], 12: s['margin'], 13: s['status'], 14: s['reason'],
            15: SOURCE_STAMP, 16: None, 17: None, 18: None,
            22: round(s['weight_kg'], 4) if s['weight_kg'] is not None else None,
        }
        for col, value in vals.items():
            ws.cell(r, col).value = value
        for col, value in zip((19, 20, 21), dims or (None, None, None)):
            ws.cell(r, col).value = round(value, 2) if value is not None else None
        for col in range(23, 42):
            src = ws.cell(template_row, col)
            if isinstance(src.value, str) and src.value.startswith('='):
                ws.cell(r, col).value = Translator(src.value, origin=src.coordinate).translate_formula(ws.cell(r, col).coordinate)
            else:
                ws.cell(r, col).value = src.value
    last_row = start_row + len(candidates) - 1
    for dv in ws.data_validations.dataValidation:
        sq = str(dv.sqref)
        if 'M' in sq and dv.formula1 and '通过' in str(dv.formula1):
            dv.add(f'M108:M{last_row}')
        if 'P' in sq and dv.formula1 and ('是' in str(dv.formula1) or '否' in str(dv.formula1)):
            dv.add(f'P108:P{last_row}')
    wb.save(WORKBOOK)
    check = load_workbook(WORKBOOK, data_only=False)
    cws = check[SHEET]
    imported = [cws.cell(r, 2).value for r in range(start_row, last_row + 1)]
    assert len(imported) == len(candidates) == 74
    assert len(set(imported)) == len(imported)
    assert all(cws.cell(r, 23).value is not None for r in range(start_row, last_row + 1))
    val_text = ' '.join(str(dv.sqref) for dv in cws.data_validations.dataValidation)
    assert f'M108:M{last_row}' in val_text and f'P108:P{last_row}' in val_text
    print(json.dumps({'imported': len(candidates), 'skipped_existing': skipped_existing,
                      'start_row': start_row, 'last_row': last_row, 'sheet_max_row': cws.max_row,
                      'validation_extended': True,
                      'fail_status': sum(1 for r in range(start_row, last_row + 1) if cws.cell(r, 13).value == '不通过'),
                      'review_status': sum(1 for r in range(start_row, last_row + 1) if cws.cell(r, 13).value == '待复核')},
                     ensure_ascii=False))

if __name__ == '__main__':
    main()

