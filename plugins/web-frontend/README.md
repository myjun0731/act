# web-frontend

웹 프론트엔드 개발용 스킬·에이전트 모음이다. React·Vue·Angular·Nuxt·Next.js·Vite 패턴과 접근성(WCAG)·i18n·모션·디자인 시스템·SEO, claude.ai HTML 아티팩트 제작을 다루고, React·Vue 코드 리뷰와 React 빌드 오류 해결 에이전트를 둔다.

```
claude plugin install web-frontend@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install web-frontend@act`로 설치한다.
- 3.0.0 재분류로 dev-toolkit에 있던 `react-reviewer`·`vue-reviewer` 에이전트와 `web-artifacts-builder` 스킬이 이 플러그인으로 옮겨 왔다. 호출 이름은 `web-frontend:<이름>`이다(예: `web-frontend:react-reviewer`).
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin web-frontend` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다. `web-artifacts-builder`는 Apache License 2.0이며 원문이 스킬 폴더의 `LICENSE.txt`에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (23)

| 스킬 | 설명 |
|---|---|
| `accessibility` | Design, implement, and audit accessible UI to WCAG 2.2 Level AA across Web, iOS, and Android — ARIA roles and labels, accessibility traits, focus man… |
| `angular-developer` | Generates Angular code and provides architectural guidance. |
| `design-system` | Generate a design system from an existing codebase or audit one for visual consistency: extract design tokens into design-tokens.json and CSS custom … |
| `frontend-a11y` | Accessibility patterns for React and Next.js — semantic HTML, ARIA attributes, form labeling, keyboard navigation, focus management, and screen reade… |
| `frontend-design-direction` | Set a product-specific frontend design direction for production UI work. |
| `frontend-patterns` | Frontend development patterns for React, Next.js, state management, performance optimization, and UI best practices. |
| `i18n-sync` | Translate and synchronize application JSON locale files using source-key usage, project terminology, and focused validation. |
| `make-interfaces-feel-better` | Apply concrete design-engineering details that make interfaces feel polished. |
| `motion-advanced` | Advanced motion patterns for React / Next.js — drag & drop, gestures, text animations, SVG path drawing, custom hooks, loaders, and imperative sequen… |
| `motion-foundations` | Motion tokens, spring presets, performance rules, device adaptation, accessibility enforcement, and SSR safety for React / Next.js using motion/react. |
| `motion-patterns` | Production-ready animation patterns for React / Next.js — button, modal, toast, stagger, page transitions, exit animations, scroll, and layout — buil… |
| `nextjs-turbopack` | Next.js 16+ and Turbopack guidance — incremental bundling, file-system caching, faster dev startup and HMR, Turbopack vs webpack tradeoffs, and the m… |
| `nuxt4-patterns` | Nuxt 4 app patterns for hydration safety, performance, route rules, lazy loading, and SSR-safe data fetching with useFetch and useAsyncData. |
| `react-native-patterns` | React Native and Expo app patterns — Expo Router navigation, state separation, TanStack Query data fetching with Zod, performant lists, NativeWind/St… |
| `react-patterns` | React 18/19 patterns including hooks discipline, server/client component boundaries, Suspense + error boundaries, form actions, data fetching, state … |
| `react-performance` | React and Next.js performance optimization patterns. Organizes 70+ rules across 8 priority categories (waterfalls, bundle size, re-render and more). |
| `react-testing` | React component testing with React Testing Library, Vitest/Jest, MSW for network mocking, accessibility assertions with axe, and the decision boundar… |
| `seo` | Audit, plan, and implement SEO improvements across technical SEO, on-page optimization, structured data, Core Web Vitals, and content strategy. |
| `ui-to-vue` | Use when the user has UI screenshots or design exports that need batch conversion into Vue 3 components, especially with Vant, Element Plus, or Ant D… |
| `vite-patterns` | Vite build tool patterns including config, plugins, HMR, env variables, proxy setup, SSR, library mode, dependency pre-bundling, and build optimizati… |
| `vue-patterns` | Vue.js 3 Composition API patterns, component architecture, reactivity best practices, Pinia state management, Vue Router navigation, and Nuxt SSR pat… |
| `web-artifacts-builder` | Suite of tools for creating elaborate, multi-component claude.ai HTML artifacts using modern frontend web technologies (React, Tailwind CSS, shadcn/u… |
| `yoruba-localization-testing` | Test Yoruba (yo) and English bilingual interfaces for tone marks, underdots, Unicode normalization, translation fallback, and accessibility. |

### 에이전트 (3)

| 에이전트 | 설명 |
|---|---|
| `web-frontend:react-build-resolver` | Diagnose and fix React build failures across Vite, webpack, Next.js, CRA, Parcel, esbuild, and Bun. |
| `web-frontend:react-reviewer` | Expert React/JSX code reviewer specializing in hook correctness, render performance, server/client component boundaries, accessibility, and React-spe… |
| `web-frontend:vue-reviewer` | Expert Vue.js code reviewer specializing in Composition API correctness, reactivity pitfalls, component architecture, template security, and Vue-spec… |
<!-- inventory:end -->

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:web-artifacts-builder` | `web-frontend:web-artifacts-builder` |
| agent | `dev-toolkit:react-reviewer` | `web-frontend:react-reviewer` |
| agent | `dev-toolkit:vue-reviewer` | `web-frontend:vue-reviewer` |
<!-- /gen:moved-in -->
