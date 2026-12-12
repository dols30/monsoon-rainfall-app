# Monsoon interface

## References

- Apple Weather: https://support.apple.com/guide/iphone/check-the-weather-iph1ac0b35f/26/ios/26
- Apple information hierarchy: https://developer.apple.com/design/human-interface-guidelines/widgets
- Software Mind weather dashboard: https://dribbble.com/shots/24367006-Weather-App-Dashboard
- Arshiya Heshmatipour weather dashboard: https://dribbble.com/shots/25261571-Weather-App-Dashboard
- Orix Creative precipitation and map study: https://dribbble.com/shots/27447337-Weather-App-UI-Mobile-Map-Precipitation-Dashboard
- Taste skill discovered on skills.sh: https://www.skills.sh/leonxlnx/taste-skill/design-taste-frontend

## Design choices

The station and observation date identify the input day. The forecast panel shows the following day. The four measurement tabs keep related inputs in pairs, with units visible above each value. An inline note distinguishes examples, imported readings and edited imports. Changing station or date keeps the measurements and flags a mismatched import. Changing observations or replacing the model hides the previous probability, download and map result.

The worksheet and forecast sit side by side above 920 px. On smaller screens, the result follows the controls and scrolls into view on submission. The station map stays open below the forecast, with a city search, zoom controls and a button list on small screens. Station selection works from the dropdown, map or list.

The palette uses light and dark surfaces with a blue accent for primary actions and selection. Controls have 10 px corners. Only the forecast and map need larger surfaces. The next-day result uses the available height of the worksheet, with light and dark overlays for legibility against the mountain image. Motion is limited to interaction feedback. Design variance 5, motion intensity 2, density 5.

## Assets

`himalayan-sky.webp` was created with the built-in imagegen tool and optimized as a local WebP. It is decorative illustration, not a camera image of the selected station or a representation of current conditions.

Final generation prompt:

> Use case: photorealistic-natural. Asset type: scenic background for a Nepal rainfall web application, not a UI mockup. Create a wide landscape photograph of distant Himalayan mountain ridges under a spacious cloudy sky, slate blue mountains, silver-white atmospheric cloud layers, muted cool gray-blue palette. Mountains occupy only bottom third, calm open clouded sky fills upper two thirds. Soft natural overcast daylight, sophisticated realistic editorial landscape photography, delicate atmospheric depth. No green scenery, no neon, no dramatic glow, no people, no text, no logos. Landscape 3:2 composition.

Interface icons come from Tabler Icons (MIT). The app loads them locally as CSS masks to inherit the text color. See TABLER-ICONS-LICENSE.txt and MAP-SOURCES.md for attribution.

## Appearance and readability

The header switch changes between light and dark appearances without rerunning the forecast. The first visit follows the device setting. An explicit choice is remembered in browser storage when available. The station map inherits the page palette, and the forecast image uses a darker overlay in dark mode. Native system fonts, tabular figures and 16 px inputs keep readings legible. On phones, tab icons move above their labels. At the narrowest widths, station and date stack while related measurements stay paired.
