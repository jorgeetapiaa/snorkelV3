/// <reference types="vite/client" />
/// Board display: "." water, "O" miss, "X" hit (see constants.ts).

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
