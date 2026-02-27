declare module "https://cdn.jsdelivr.net/pyodide/v0.25.1/full/pyodide.js" {
  export function loadPyodide(options: { indexURL: string }): Promise<any>;
}
