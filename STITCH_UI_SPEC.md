# Stitch UI Spec - StudyMate AI Learning Workbench

## Source

- Stitch project: `StudyMate AI Learning Workbench`
- Project ID: `14491517246893297743`
- Design system: `Academic Intelligence Workbench`
- Project type: `TEXT_TO_UI_PRO`
- Last updated: `2026-07-15T11:29:58.894192Z`

## Screens Found

| Page | Mode | Stitch screen |
| --- | --- | --- |
| Home | Light | `projects/14491517246893297743/screens/1e412405f48b45e190975870462333f1` |
| Home | Dark | `projects/14491517246893297743/screens/dd1fe75efe6343b18c3c8903f6371cc3` |
| Library | Light | `projects/14491517246893297743/screens/5da14e697ba44e069f2eb9246d0840c5` |
| AI Chat | Light | `projects/14491517246893297743/screens/4349cd256a41478aa4ea7c855b2f6b8b` |
| AI Chat | Dark | `projects/14491517246893297743/screens/0fc1d9937b1e4aef840da18c54fe1e18` |
| Knowledge Cards | Light | `projects/14491517246893297743/screens/35966e5a1c4d498bb71e90d26aea439f` |
| Review Center | Light | `projects/14491517246893297743/screens/07f1f16862394a56bd39a900142693bb` |
| Settings | Light | `projects/14491517246893297743/screens/e0f56c2723014d8e997c26ab488db48b` |
| PRD | Markdown | `projects/14491517246893297743/screens/12265246748660790674` |

## Product Direction

The UI should feel like a focused academic AI workbench: quiet, structured, reliable, and information-dense without feeling crowded.

Implementation priorities:

- Clarity over decoration.
- Use clear `1px` borders to define functional areas.
- Avoid heavy gradients, blurred blobs, and decorative effects.
- Keep all primary pages inside a centered workbench content area.
- Preserve strong day/night theme consistency across page navigation.

## Layout Tokens

- Sidebar width: `260px`
- Max content width: `1120px`
- Main content padding: `2rem`
- Gutter: `1.5rem`
- Section gap: `2rem`
- Internal card gap: `1rem`
- Shape radius: `8px`
- Status chips: pill radius
- AI avatar: circular

## Typography

- Headlines: `Hanken Grotesk`
- Body: `Inter`
- Metadata / technical labels: `JetBrains Mono`

Type scale:

- `headline-xl`: 36px / 44px / 700
- `headline-lg`: 28px / 36px / 600
- `headline-md`: 20px / 28px / 600
- `body-lg`: 18px / 28px / 400
- `body-md`: 16px / 24px / 400
- `body-sm`: 14px / 20px / 400
- `label-md`: 12px / 16px / 500 / mono / 0.05em
- `label-sm`: 12px / 16px / 600

Note for implementation: Streamlit may not reliably load external fonts offline. Use CSS font stacks with these fonts first and system fallbacks.

## Light Theme

- Background: `#F8FAFC` / `#f7f9fb`
- Surface: `#FFFFFF`
- Surface low: `#f2f4f6`
- Surface container: `#eceef0`
- Primary: `#3B82F6`
- Primary strong: `#0058be`
- Text: `#191c1e`
- Muted text: `#424754`
- Secondary text: `#64748b`
- Border: `#E2E8F0`
- Outline: `#727785`
- Error: `#ba1a1a`
- Error container: `#ffdad6`

## Dark Theme

- Background: `#0F172A`
- Surface/card: `#1E293B`
- Border: `#334155`
- Text: off-white / high contrast
- Primary inverse: `#adc6ff`

Implementation note: current app uses `#070C14` dark background. When applying Stitch design, align to `#0F172A` unless existing contrast issues require keeping the deeper tone.

## Component Rules

### Sidebar

- Fixed left navigation.
- Current page is highlighted.
- Navigation items should be compact and bordered/filled only on active state.
- Theme toggle remains in sidebar.
- If sidebar is collapsed, Streamlit's reopen button must remain visible.

### Cards / Containers

- Use white or dark surface depending on theme.
- Every functional area should have `1px` border.
- Use faint shadow only for subtle lift.
- Avoid nested card-on-card decoration unless the inner element is a repeated item or citation.

### Buttons

- Primary: solid `#3B82F6`, white text, 8px radius.
- Secondary: outlined/ghost with border `#E2E8F0`, muted text.
- AI action: blue outline or light-blue tint.

### Inputs

- Background: surface color.
- Border: `1px` normal, stronger blue focus.
- Radius: 8px.
- Input fields, select boxes, and search bars must look like explicit controls, not invisible text.

### Library Table

- Prefer clean rows with borders.
- Use mono labels for metadata such as file size, timestamps, chunk counts.
- Status uses pill badges or colored dot plus label.

### AI Chat

- User messages: right aligned or visually distinct, lighter structure.
- AI messages: bordered response card with surface background.
- AI avatar: circular, professional, minimal.
- Source citations: nested small cards with file/source label.
- Input area: large fixed-bottom or page-bottom workbench input aligned with chat content width.
- While response is pending, disable new input and show loading state.

### Knowledge Cards

- Structured card grid.
- Each card includes title, AI explanation, source document, mastery status.
- Metadata can use mono label style.
- Cards must represent AI-generated knowledge points, not raw text chunks.

### Review Center

- Metric cards at top.
- Progress bar below metrics.
- Main review card with current index, title, question.
- Answer panel appears below when toggled.
- Three feedback actions: `不会`, `模糊`, `记住了`.

### Settings

- Four structured panels:
  - Model connection
  - Learning mode
  - Retrieval mode
  - Data management
- Each setting should include short helper text.
- API Key missing state must guide user clearly.

## Implementation Notes For Streamlit

- Centralize design tokens in `src/ui_theme.py`.
- Keep existing business logic intact.
- Avoid replacing working data / AI code unless required by UI.
- Use `st.container(border=True)` where native borders work, but override CSS to match Stitch tokens.
- Use custom HTML only for layout blocks that Streamlit cannot express cleanly.
- Verify both day and night mode after every page navigation.

