// Iconos simples en línea (sin librerías): decorativos, siempre acompañados de texto.
const base = { width: 24, height: 24, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true, focusable: false };

export const IconoInicio = (p) => (
  <svg {...base} {...p}><path d="M3 11.5 12 4l9 7.5" /><path d="M5 10v10h14V10" /><path d="M10 20v-6h4v6" /></svg>
);
export const IconoCajas = (p) => (
  <svg {...base} {...p}><path d="M3 8l9-5 9 5v8l-9 5-9-5V8z" /><path d="M3 8l9 5 9-5" /><path d="M12 13v8" /></svg>
);
export const IconoAlerta = (p) => (
  <svg {...base} {...p}><path d="M12 3 2 20h20L12 3z" /><path d="M12 10v4" /><path d="M12 17.5v.01" /></svg>
);
export const IconoRecargar = (p) => (
  <svg {...base} {...p}><path d="M20 11a8 8 0 1 0-2.3 5.7" /><path d="M20 5v6h-6" /></svg>
);
export const IconoSalir = (p) => (
  <svg {...base} {...p}><path d="M10 4H5v16h5" /><path d="M15 8l4 4-4 4" /><path d="M19 12H9" /></svg>
);
export const IconoSinConexion = (p) => (
  <svg {...base} {...p}><path d="M2 8.5a15 15 0 0 1 20 0" /><path d="M5 12a10 10 0 0 1 14 0" /><path d="M8.5 15.5a5 5 0 0 1 7 0" /><path d="M12 19v.01" /><path d="M3 3l18 18" /></svg>
);
export const Logo = ({ tamano = 36 }) => (
  <svg width={tamano} height={tamano} viewBox="0 0 64 64" aria-hidden="true" focusable="false">
    <rect width="64" height="64" rx="14" fill="#2E6B34" />
    <circle cx="32" cy="32" r="17" fill="#F2B705" />
    <path d="M32 19c-6 5-6 20 0 26 6-6 6-21 0-26z" fill="#2E6B34" opacity=".9" />
  </svg>
);

export const IconoMas = (p) => (
  <svg {...base} {...p}><path d="M12 5v14" /><path d="M5 12h14" /></svg>
);
export const IconoChevron = (p) => (
  <svg {...base} {...p}><path d="M9 5l7 7-7 7" /></svg>
);
export const IconoAtras = (p) => (
  <svg {...base} {...p}><path d="M15 5l-7 7 7 7" /></svg>
);
export const IconoCatalogos = (p) => (
  <svg {...base} {...p}><path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3V4z" /><path d="M5 17a3 3 0 0 1 3-3h11" /><path d="M9 8h6" /></svg>
);
