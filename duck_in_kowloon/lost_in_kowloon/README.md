# React + Vite

## Temporary homepage

The homepage currently shows the duck's journey to Copenhagen, starting at
midnight Copenhagen time on 20 December 2026. Set
`COMING_SOON_ARRIVAL_DATE` in the server environment or the ignored `.env`
file to the arrival date in `YYYY-MM-DD` format. The date is interpreted as
midnight Copenhagen time and is not included in the page, though it may be
estimated by observing the duck's movement. Restart the application after
changing the setting.

To restore the original homepage after opening, change the homepage route in
`index/urls.py` from `ComingSoonView.as_view()` to `IndexView.as_view()`.

The newsletter form displays the latest consent text and submits the email,
source and confirmed consent to the subscriptions API. Existing subscribers
receive the same success response without their records being changed. Run
`poetry run python manage.py migrate` and `poetry run python manage.py collectstatic`
when deploying the signup feature.

The existing consent wording refers to an unsubscribe link and privacy policy;
make those available before sending newsletters.

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is enabled on this template. See [this documentation](https://react.dev/learn/react-compiler) for more information.

Note: This will impact Vite dev & build performances.

## Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.
