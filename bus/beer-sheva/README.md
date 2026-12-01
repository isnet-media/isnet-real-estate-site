# מתי יש אוטובוס? | באר שבע נט

Public entry point: https://isnet.co.il/bus/beer-sheva/

Local and intercity scheduled bus search, plus separately labeled rail departures from Beer Sheva Center and Beer Sheva North–University. Near-stop distances are straight-line estimates. An unverified address is never passed off as an exact house location, and the app does not claim live arrivals. The local date and time are in Asia/Jerusalem.

Bus and rail come from the Ministry of Transport national GTFS feed. The city is `באר שבע`, official street locality code 9000. Daily refreshes rebuild and test all data before committing to main; a successful refresh triggers the existing Pages deployment. Unpublished source without the first complete datasets is intentionally excluded from staging.

Tests: `node --test bus/beer-sheva/*.test.cjs`; `node bus/beer-sheva/browser-smoke.cjs` with Playwright and Leaflet; `node bus/beer-sheva/production-smoke.cjs`.
