# VTB online queue: iPhone versions (393×852)

These are mobile versions of the kiosk online-queue screens, sized for Figma's default iPhone frame (iPhone 16, 393×852 pt). Each SVG imports into Figma as separate named layers with live text.

- `vtb-mobile-onlayn-novbe.svg`: the menu, with Yeni qeydiyyat and Qeydiyyatın redaktəsi cards and Ana səhifə (disabled)
- `vtb-mobile-qeydiyyat-redakte.svg`: sign-in to edit a registration (phone, registration code, Növbəti)
- `vtb-mobile-yeni-qeydiyyat.svg`: new registration, with the 8 fields in one column and Müraciəti göndər

How the layout changes from the kiosk:
- The white header is 108 pt tall, which leaves the top 54 pt clear for the iOS status bar. The clock is dropped because the phone shows its own.
- Everything is one column with 16 pt side margins. Fields and buttons are 52 pt tall, cards are 80 pt, and every touch target is at least 44 pt.
- Long titles and subtitles wrap onto two lines, as separate text layers.
- Type is VTB Group with an Inter fallback. Sizes are 28/24 pt for titles, 17 pt for labels and 15–16 pt for body and placeholder text.
- The icons come from `kiosk-design/icons`, and the stripe pattern is rescaled to fit the phone.

## Pixel-size versions (`3x/`, 1179×2556)

The 393×852 files are in points, the unit Figma's iPhone frames and iOS developers use. An iPhone screen has 3 pixels per point, so the real screen is 1179×2556 px. `3x/` holds the same three screens built at that pixel size, with every coordinate, font size and stroke multiplied by 3 so they import into Figma at true size. Use them if you need full-pixel artboards. For normal Figma iPhone work, use the 393×852 files and export at 3x.
