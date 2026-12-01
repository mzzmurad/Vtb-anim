# VTB queue kiosk home screen (direction H)

`vtb-kiosk-home-H.svg` is the 1200×800 home screen built for Figma: drag it onto a Figma canvas, or use File › Import.
Every element comes in as its own named layer:

- **Background**: Gradient (#0250BF → #1E7BE0 → #67C6FF), Logo mark (background) › Bar 1–3
- **Header**: Logo (mark + "VTB"), Language switch (AZ active, EN, RU), Time, Divider
- **Greeting**: Title, Subtitle (live text)
- **Service cards**: one group per card › Card background (drop shadow), Icon tile, Icon, Label, Chevron
- **Footer**: Button - Onlayn növbə, Button - Ana səhifə (disabled)

Text is set in Inter. Swap in VTB Group in Figma if it is installed.
`assets/` holds the logo mark (#00AEEF, exact geometry) and each icon as a separate SVG.
The slow bar motion on the published canvas isn't in the SVG. Recreate it in Figma with Smart Animate or in After Effects.

# Queue wait screen (direction H)

`vtb-queue-wait-H.svg` is the 1200×800 wait screen, also built for Figma import. Its layers: Background (gradient + logo mark bars), Header (logo, time), Promo slot (a 440×632 placeholder: drop your promo image in), and Queue board (title, column headers, one group per row with Row background, Ticket, Arrow and Desk). The top row is the "now calling" state: a white card with navy text. Waiting rows are translucent white.

# Home screen, navy version

`vtb-kiosk-home-navy.svg` is the 2000×1250 navy home screen (white header, navy body, diagonal stripe pattern), built for Figma import. Its layers: Background (navy fill, Stripe pattern › Stripe 1–16), Header (header background, logo, language switch, time), Greeting, Service cards (Card background, Icon tile, Icon, Label, Chevron), and Footer buttons.
Text is set as "VTB Group" with an Inter fallback, so it switches automatically where VTB Group is installed. The stripes are white at 28% opacity, tapering from 34 px to 3 px.

# Queue wait screen, navy version

`vtb-queue-wait-navy.svg` is the 1600×900 wait screen that matches the navy home screen, built for Figma import. Its layers: Background, Header (logo, time), Promo slot › Promo image, and Queue board (title, divider, column headers, a "now calling" row and a waiting row, each with Row background, Ticket, Arrow (Line + Head) and Desk, then the wait message).
The promo image is cropped from the supplied screenshot (also in `assets/promo-placeholder.png`), so it is low resolution. Replace it with the original artwork in Figma.

# Sub-screens, navy version

`vtb-kiosk-kassa-navy.svg` (Kassa əməliyyatları › Valyuta mübadiləsi) and `vtb-kiosk-valyuta-navy.svg` (Valyuta mübadiləsi › Hesaba mədaxil) are 1680×1050 (the home screen scaled by 0.84, with true coordinates) and match the navy home screen. They add a Title row (Button - Back plus the page title). Both footer buttons are white because "Ana səhifə" is active on sub-screens. The "Hesaba mədaxil" card has no chevron because it is the last step.
`vtb-kiosk-kommunal-navy.svg` (Kommunal ödənişlər › Plastik kartlar) and `vtb-kiosk-plastik-kartlar-navy.svg` (Plastik kartlar › Kartın alınması) use the same 1680×1050 template. "Kartın alınması" is the last step, so it has no chevron.

# Online queue flow, navy version (1680×1050)

- `vtb-kiosk-onlayn-novbe-navy.svg`: the Onlayn növbə menu, with Yeni qeydiyyat and Qeydiyyatın redaktəsi cards
- `vtb-kiosk-qeydiyyat-redakte-navy.svg`: the sign-in form for editing a registration (phone, registration code, Növbəti)
- `vtb-kiosk-yeni-qeydiyyat-navy.svg`: the new registration form (8 fields, Müraciəti göndər)

Inputs are white fields with grey placeholder text. Dependent dropdowns (Xidmət, Tarix, Vaxt) are shown disabled in solid #B8C4D8. The primary button keeps the original look: a rectangle shaped like the inputs, dark navy #0B2A6F, white label on the left and a white arrow on the right, with a 2 px white outline at 40% so it stays visible on the navy background. The footer shows only Ana səhifə, because these screens are already inside Onlayn növbə.

# Service icons

`vtb-kiosk-service-icons.svg` shows all eleven icons on icon tiles, each in its own named group, ready to drag into Figma. `icons/` holds each icon as a separate 24×24 SVG: outline style, 1.5 px stroke, round caps and joins, navy #0A3A7E.

| File | Card | Meaning |
|---|---|---|
| icon-valyuta-mubadilesi.svg | Valyuta Mübadiləsi | $ coin and ₼ coin with swap arrows |
| icon-kredit-sifarisi.svg | Kredit Sifarişi | Hand receiving a ₼ coin |
| icon-emanet.svg | Əmanət | Piggy bank with a coin going in |
| icon-huquqi-sexs-ve-ferdi-sahibkar.svg | Hüquqi Şəxs və Fərdi Sahibkar | Office building next to a person |
| icon-hesab-uzre-emeliyyatlar.svg | Hesab Üzrə Əməliyyatlar | Wallet with in and out arrows |
| icon-kreditler-uzre-emeliyyatlar.svg | Kreditlər Üzrə Əməliyyatlar | Loan document with a % sign |
| icon-plastik-kartlar.svg | Plastik Kartlar | Two stacked cards |
| icon-onlayn-novbe.svg | Onlayn növbə button | Phone with a clock: booking a time online |
| icon-ana-sehife.svg | Ana səhifə button | House with a door: back to the home screen |

# Online queue code entry, navy version (1680×1050)

`vtb-kiosk-onlayn-novbe-kod-navy.svg` has the centered Onlayn növbə title, a code field (label plus 5 slot dashes) with an attached submit button shown disabled (#B8C4D8, white arrow), and a white round keypad with navy digits and a red backspace key. Each key is its own group.
| icon-yeni-qeydiyyat.svg | Yeni qeydiyyat | Calendar with a plus: book a new slot |
| icon-qeydiyyatin-redaktesi.svg | Qeydiyyatın redaktəsi | Same calendar with a pencil: change a booking |

# Ticket printing screen, navy version (1680×1050)

`vtb-kiosk-bilet-cap-navy.svg` shows "BİLET" above a white ticket card with the number in navy (A033), then "ÇAP OLUNUR". It is a short transition screen, so it has only the logo and time in the header: no language switch, back button or footer buttons.
