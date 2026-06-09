# Email Template Guidelines (example house style — SWEAT Wallet)

> Authoritative reference for all email templates published via the MoEngage Email Template Factory.
> Always read this document before building or reviewing a template.

---

## 1. Template Structure

### Required Components (every email must have all three)

| Component | Purpose |
|-----------|---------|
| `header` | Top banner image — brand identity |
| `disclaimer` | Crypto investment disclaimer — regulatory requirement |
| `footer` | Social links + legal links — required by email law |

### Component Ordering Rules

```
[jinja_block]  ← optional, MUST be first if used
header
spacer(32)
title (h1)
spacer(20)
... content ...
spacer(20)
disclaimer
spacer(20)
footer
```

**Strict rules:**
- `jinja_block` must be the FIRST component (index 0)
- `header` must come before any content (title, text, button, image)
- `disclaimer` must come before `footer`
- `footer` must be the LAST component (spacers after footer are permitted but discouraged)
- Only ONE `jinja_block` per template

### Component Reference Summary

| Component | Key Parameters | Notes |
|-----------|---------------|-------|
| `header` | image_url, link_url, alt_text | Full-width banner, 480px |
| `title` | text, level(1/2), align, color | h1=16px, h2=14px |
| `text` | text, size(default/small), align, color | HTML allowed |
| `button` | text, link, align, variant, size, color, border_radius | See CTA compliance |
| `spacer` | height | Common: 12, 16, 20, 32 |
| `divider` | color, thickness | Built-in 10px padding |
| `image` | image_url, link_url, alt_text, width | Place after button |
| `disclaimer` | text, use_content_block | Crypto disclaimer |
| `footer` | social_links, legal_links, background_color | Always last |
| `jinja_block` | jinja_code | Always first if used |

---

## 2. Spacing System

### The Golden Rule: No Double Spacers

When two components that each require a mandatory spacer are **adjacent**, use **only ONE spacer** at the higher value.

```
# WRONG ❌
button
spacer(16)
spacer(20)   ← double spacer!
disclaimer

# CORRECT ✓
button
spacer(20)   ← disclaimer wins (20px > 16px)
disclaimer
```

### Divider Rule

Dividers have **built-in 10px padding** top and bottom. **Never** add a spacer before or after a divider.

```
# WRONG ❌
spacer(16)
divider
spacer(16)

# CORRECT ✓
divider
```

### Required Spacer Heights

| Context | Height |
|---------|--------|
| After header | 32px |
| After h1 title | 20px |
| After h2 title | 12px |
| Before/after button | 16px |
| Before/after image | 16px |
| Before/after disclaimer | 20px |
| Between content sections | 16px |

### Priority Order (higher value wins when adjacent)

1. Disclaimer: **20px**
2. Title (h1): **20px**
3. Button: **16px**
4. Image: **16px**
5. Generic section: **16px**
6. Title (h2): **12px**
7. Divider: **built-in** (no extra spacer)

### Common Adjacency Examples

| Components | Spacer |
|-----------|--------|
| header → title | 32px |
| h1 title → text | 20px |
| text → button | 16px |
| button → text | 16px |
| button → disclaimer | 20px (disclaimer wins) |
| image → button | 16px |
| text → divider | none (divider has built-in) |
| divider → text | none (divider has built-in) |
| h2 title → text | 12px |

---

## 3. Jinja Personalization

### Position Rule

A single `jinja_block` must be the **first** component. All variable definitions go there.

```json
{
  "type": "jinja_block",
  "jinja_code": "{% set first_name = UserAttribute['first_name']|default('there') %}\n{% set balance = UserAttribute['sweat_balance']|default(0) %}"
}
```

### The `|default()` Requirement (enforced by validator)

Every `UserAttribute` access **must** use the `|default()` filter. No exceptions.

```jinja
{# WRONG ❌ #}
{{ UserAttribute['first_name'] }}

{# CORRECT ✓ #}
{{ UserAttribute['first_name']|default('there') }}
```

### UserAttribute Patterns

```jinja
{# String with fallback #}
{% set name = UserAttribute['first_name']|default('there') %}

{# Number with zero fallback #}
{% set balance = UserAttribute['sweat_balance']|default(0) %}

{# Conditional personalization #}
{% if UserAttribute['is_premium']|default(false) %}
  ... premium content ...
{% else %}
  ... standard content ...
{% endif %}
```

### Inline Jinja in Text Components

Text components may contain Jinja expressions:
```html
<p>Hi {{first_name}}, your balance is <strong>{{balance}} SWEAT</strong></p>
```
Note: inline `UserAttribute` access in `text` components also requires `|default()`.

---

## 4. CTA Compliance (Non-Financial Advice Rule)

### Prohibited Patterns in Button Text

The following patterns are **prohibited** and will block publishing:

| Pattern | Why Prohibited |
|---------|---------------|
| `free` | Implies no-risk financial benefit |
| `guaranteed` | Makes financial guarantees |
| `earn free` | Specific prohibited phrase |
| `double your` | Implies guaranteed doubling |

### Button Text Guidelines

**Good CTA examples:**
- "Start Staking"
- "Explore Rewards"
- "View My Balance"
- "Open App"
- "Learn More"
- "Claim Now" ← check context, avoid implying free money

**Bad CTA examples:**
- "Earn Free SWEAT" ❌
- "Get Guaranteed Returns" ❌
- "Double Your Tokens" ❌
- "Free Staking Bonus" ❌

### General Compliance Notes

- All financial references must be accompanied by appropriate risk disclosure
- The standard crypto disclaimer covers this for most content
- Custom disclaimers must not weaken the standard disclaimer language

---

## 5. Localization Guidelines

### Naming Convention

| Field | Format | Example |
|-------|--------|---------|
| template_id | `{base}_{locale}` | `welcome_email_es` |
| template_name | `{Base Name} ({LOCALE})` | `Welcome Email (ES)` |
| template_version | `v{major}.{minor}` | `v1.0` |

Note: MoEngage's `locale`, `variation`, and `group_id` API fields are non-functional. Locale info is encoded in the name only.

### What to Localize

| Element | Localize? | Notes |
|---------|-----------|-------|
| Body text | ✓ Yes | Translate fully |
| Headings | ✓ Yes | Translate fully |
| Button text | ✓ Yes | Must still comply with CTA rules |
| Subject line | ✓ Yes | Keep concise |
| Preview text | ✓ Yes | Keep under 90 chars |
| Image URLs | ✗ No | Keep original unless locale-specific assets exist |
| Link URLs | ✗ No | Keep original unless locale-specific pages exist |
| Jinja variable names | ✗ No | Never translate `{{first_name}}` → `{{prénom}}` |
| Jinja expressions | ✗ No | Preserve `{{...}}` and `{%...%}` blocks exactly |
| Footer URLs | ✗ No | Privacy/terms URLs are global |

### Jinja in Localizable Text

When text contains Jinja expressions, preserve the expression and translate the surrounding text:

```
EN: "<p>Hello {{first_name}}, welcome to SWEAT Wallet!</p>"
ES: "<p>Hola {{first_name}}, ¡bienvenido a SWEAT Wallet!</p>"
DE: "<p>Hallo {{first_name}}, willkommen bei SWEAT Wallet!</p>"
```

### Localization Workflow

1. `search_templates` → find source template
2. `analyze_template` → get content_map (structured text nodes)
3. Translate all nodes where `localizable: true`
4. `localize_template(publish=True)` → create translated template
5. `compare_templates` → verify the diff looks correct

---

## 6. Text Formatting

### Allowed HTML Tags in Text Components

| Tag | Use |
|-----|-----|
| `<strong>` / `<b>` | Bold emphasis |
| `<em>` / `<i>` | Italic emphasis |
| `<br>` | Line break |
| `<a href="...">` | Hyperlinks (styled pink by default) |
| `<p>` | Paragraphs (margin:0, padding:0) |

### Prefer Emoji Bullets Over `<ul>`/`<li>`

Unless the email already has heavy emoji usage, prefer:
```html
<p>🏆 Earn SWEAT every step</p>
<p>💎 Stake and grow your balance</p>
<p>🌍 Use SWEAT worldwide</p>
```

Over:
```html
<ul>
  <li>Earn SWEAT every step</li>
  ...
</ul>
```

### Text Size Guidance

| Size | Font | Use for |
|------|------|---------|
| h1 (level=1) | 16px bold | Main email title — one per email |
| h2 (level=2) | 14px bold | Section headers |
| default text | 14px | Body content |
| small text | 12px | Fine print, secondary info |

---

## 7. Accessibility

### Alt Text Requirements

- `header` component: always provide a descriptive `alt_text`
- `image` components: always provide a descriptive `alt_text`
- Button links open in `_blank` — no additional ARIA needed

### Color Contrast

- Body text: `#0a051c` on white `#ffffff` ✓ (high contrast)
- Primary button: white `#ffffff` on pink `#ff0d75` ✓ (AA compliant)
- Secondary button: white `#ffffff` on dark `#19033a` ✓ (AAA compliant)
- Disclaimer text: `#8c8c8c` on `#f9f9f9` — acceptable for fine print

### Semantic Headings

- One `h1` per email (validator warns on multiple h1s)
- Use `h2` for section headers within the email body
- Don't skip heading levels (don't go from h1 to a non-heading)

---

## 8. Template Patterns

### Welcome Email

```
jinja_block (define first_name)
header
spacer(32)
title: "Welcome to SWEAT Wallet, {{first_name}}!" (h1)
spacer(20)
text: brief welcome message (2-3 sentences)
spacer(16)
button: "Open App" or "Explore SWEAT" (primary, center)
spacer(20)
disclaimer
spacer(20)
footer
```

### Transactional / Notification

```
header
spacer(32)
title: "Your [action] is complete" (h1)
spacer(20)
text: confirmation details
spacer(16)
button: "View Details" (primary)
spacer(20)
disclaimer
spacer(20)
footer
```

### Re-engagement

```
jinja_block (optional: define days_inactive)
header
spacer(32)
title: "We miss you, {{first_name}}!" (h1)
spacer(20)
text: re-engagement message
spacer(16)
button: "Return to SWEAT" (primary, center)
spacer(16)
image: promotional banner (after button)
spacer(20)
disclaimer
spacer(20)
footer
```

### Newsletter / Update

```
header
spacer(32)
title: "SWEAT Update: [Topic]" (h1)
spacer(20)
title: "Section 1" (h2)
spacer(12)
text: section content
divider
title: "Section 2" (h2)
spacer(12)
text: section content
spacer(16)
button: "Read More" (primary)
spacer(20)
disclaimer
spacer(20)
footer
```

---

## 9. Pre-Publication Checklist

### Validation
- [ ] `build_email_template` returns zero errors
- [ ] All warnings reviewed and addressed where possible
- [ ] `debug=True` used to inspect HTML in browser before publishing

### Content
- [ ] Subject line < 50 characters
- [ ] Preview text < 90 characters
- [ ] All button CTAs comply with non-financial advice rule
- [ ] No footer content duplicated in body (social links, privacy, terms, help)
- [ ] Images have descriptive alt text
- [ ] Header has alt text

### Jinja / Personalization
- [ ] All `UserAttribute` accesses use `|default()`
- [ ] Variables tested with empty/null values
- [ ] Conditional blocks tested for all branches

### Localization
- [ ] Locale encoded in template_id and template_name
- [ ] Subject line translated
- [ ] Preview text translated
- [ ] All localizable nodes translated
- [ ] Jinja expressions preserved in translated text
- [ ] `compare_templates` reviewed to verify diff

### Mobile Preview
- [ ] Template renders at 480px width (max)
- [ ] Images are responsive (`width:100%`)
- [ ] Button text doesn't wrap unexpectedly
- [ ] Font fallbacks specified (Gilroy → Arial → sans-serif)
