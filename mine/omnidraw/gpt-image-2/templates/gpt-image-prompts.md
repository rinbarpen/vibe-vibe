# GPT-Image-2 Prompt Templates

Copy-paste templates by category. Replace `[...]` with content.

---

## Illustration

### Storybook / Editorial
```
A [watercolor/digital/ink] illustration of [subject], [setting details], [medium-specific qualities], [lighting], [color palette — 3-4 colors], [mood]. [Style reference — e.g., children's book, editorial, vintage]. No text. Clean composition.
```

### Fantasy / Sci-Fi
```
A [fantasy/sci-fi] illustration: [subject description], [world/environment details], epic scale, dramatic [lighting direction], [color scheme], concept art style, cinematic wide shot. Rich detail, atmospheric.
```

### Character Art
```
Character illustration: [description — species, features, clothing, pose], [expression], [setting/background], [art style — anime, painterly, semi-realistic], [lighting — rim light, ambient, studio]. Strong silhouette, expressive.
```

---

## Concept Art

### Environment
```
Environment concept art: [location description], [time of day], [weather/atmosphere], [key architectural or natural features], wide establishing shot, atmospheric perspective, digital painting, cinematic lighting, 1792x1024.
```

### Prop / Object
```
Prop design: [object description], [material], [style — sci-fi, fantasy, modern, historical], isometric view with multiple angles, technical detail, neutral background, concept art sheet style.
```

---

## Photo-Realistic

### Interior
```
Photorealistic interior: [room type, style — minimalist/mid-century/industrial], [key furniture and decor], [lighting — natural window light, ambient, accent], [color palette], shot on [24mm/35mm/50mm] lens, architectural photography, 8k detail.
```

### Food
```
Professional food photography: [dish description], [plating/presentation], [props — plate, utensils, ingredients], [lighting — natural soft window light, side light], shallow depth of field, rustic surface, garnished, mouth-watering, Michelin quality.
```

### Product
```
Product photography: [product], [material/finish], [background — studio clean, lifestyle context], [lighting — softbox, dramatic edge], [angle — hero shot, 45°, flat lay], commercial quality, sharp reflections.
```

### Nature / Landscape
```
[Landscape type], [season], [weather], [time of day — golden hour, blue hour, overcast], [specific flora/fauna], [composition — wide panoramic, intimate detail], National Geographic quality, breathtaking detail, 1792x1024.
```

---

## Logo & Icon

### Logo
```
Logo design for [brand/company]: [what it does], [key symbol/motif], [style — minimalist, geometric, vintage, wordmark, lettermark], [color palette], clean vector style, white background. Professional brand identity. No text other than logo.
```

### App Icon
```
App icon for [app name]: [core function], [visual metaphor], [style — flat, gradient, glassmorphism], [vibrant/subtle] colors, rounded corners, centered composition, recognizable at small sizes. No text.
```

### Favicon
```
Simple icon of [subject]: minimalist, single color, solid silhouette, centered on white background, scalable vector aesthetic, recognizable at 16x16 pixels.
```

---

## Abstract / Background

### Desktop Wallpaper
```
Abstract [style — geometric, fluid, gradient, cosmic] wallpaper, [color palette], [mood — calm, energizing, dark], minimal composition with space for icons, 1792x1024, 8k.
```

### Presentation Background
```
Subtle abstract background for slide: [color scheme], soft gradient with [geometric/organic] elements in [position — corner, edge, centered fade], ample negative space for text, 1792x1024.
```

### Texture / Pattern
```
Seamless [type] texture: [description — marble, wood, fabric, geometric], [colors], tileable, high contrast details, photographic quality for [use case — UI, print, 3D material].
```

---

## Academic Paper Figure (De-AI Top-Conf Style)

Follow [academic-figure-craft.md](../../references/academic-figure-craft.md) before filling placeholders. Pick one 2022–2025 Best Paper paradigm (A: Patch/Token Capsule like MAE/VGGT; B: 3D Perspective + Mechanism Matrix like VAR/OmniMotion; C: Visual-Overlay Pipeline like UniAD/SAM 2; D: Mechanism + Evidence Split like Gated Attention/AlphaEdit; E: Loop/Bezier Flow like CollabLLM/VideoPoet).

```text
Create a publication-style [FIGURE TYPE: method overview / architecture / teaser] for [TARGET VENUE], on a pure flat white background (#FFFFFF), wide double-column landscape layout.

Visual paradigm & layout:
- Follow [PARADIGM A/B/C/D/E] visual grammar.
- Compress conventional stages ([STANDARD MODULES]) into lightweight borderless light-gray bars (#F2F3F5) or thin-outline capsules; dedicate visual weight and visible internal mechanism to [CORE CONTRIBUTION].
- Represent inputs and intermediate states as concrete visual objects ([REALISTIC THUMBNAIL / PATCH GRID / 3D FEATURE PYRAMID / TOKEN STRIPS / MASK MATRIX]) instead of generic text boxes.
- Do NOT draw a uniform grid of equal-sized rounded pastel/macaron cards. No heavy clumsy black borders around every box, no 3D bevels, no drop shadows.

Scientific topology & comparison:
- Narrative structure: [ALIGNED BASELINE VS PROPOSED PATHS OR STAGE 1 | STAGE 2 SPLIT].
- Exact data flow: [NODES, ARROWS, BRANCHES, MERGES].
- Core mechanism detail: [INTERNAL OPERATION / MASK / ROUTING / PROJECTION].
- Do NOT invent modules, arrows, numbers, or experimental results.

Color & grayscale hierarchy:
- Keep 80-90% neutral palette (white, light gray, charcoal); reserve 1-2 controlled accent hues ([ACCENT 1] for [CATEGORY], [ACCENT 2] for [CORE FOCUS]).
- Hue distinguishes category, saturation emphasizes the core contribution, and luminance/shape must preserve clear hierarchy when converted to grayscale.

Exact visible-text whitelist:
["LABEL 1", "LABEL 2", "LABEL 3", ...]
Render ONLY these exact labels with the specified spelling and capitalization at [LOCATIONS]. No extra words, secondary gray subtitles, hyperparameter dumps, fake text lines, or watermarks. Typography: crisp publication serif/sans, refined scale (not oversized bold slide headers).
```

After generation, run `python3 ../../scripts/grayscale_check.py <output.png>` to inspect grayscale luminance hierarchy, text whitelist fidelity, and arrow connectivity; apply targeted edits for any broken lines or label errors.

