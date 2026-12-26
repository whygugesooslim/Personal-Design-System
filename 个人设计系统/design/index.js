/* Generated project entry. */
import { PersonalDesign } from "../dist/runtime.js";
import "../dist/results.js";
import "../dist/table.js";
export { PersonalDesign };
if (typeof window !== "undefined") window.PersonalDesign ??= PersonalDesign;
if (typeof window !== 'undefined') {
  const { hostname, pathname, search } = window.location;
  const inspect = new URLSearchParams(search).get('pds-check');
  if (inspect === '1' || (inspect === null && (
      ['localhost', '127.0.0.1', '[::1]'].includes(hostname) || pathname.endsWith('/design/reference.html')))) {
    const inspector = "../dist/check-geometry.js";
    PersonalDesign.checkReady = import(/* @vite-ignore */ /* webpackIgnore: true */ inspector)
      .then(({installGeometry}) => installGeometry(PersonalDesign),
            error => { console.warn('本地几何自检未加载', error); return false; });
  }
}
export const project = Object.freeze({"id": "handbook", "version": "0.17.0", "release": "0.17.0", "theme": "clay", "themes": ["clay", "neutral"], "materials": ["semantic-tokens", "linear-icons", "button", "field", "selection", "table", "specimen", "panel-notice", "context-actions", "checkbox", "disclosure", "overlay-panel", "page-layouts", "switch", "effect-04", "effect-18", "effect-47", "effect-60", "effect-62"], "assets": {}});
export function assetURL(role){const asset=project.assets[role];if(!asset)throw new Error("未登记素材角色："+role);return new URL(asset.path,import.meta.url).href;}
const picker = "<div class=\"pds-content-segment\" data-pds-selection=\"segment\" aria-label=\"配色主题\"><input type=\"hidden\" data-selection-value data-default-value=\"clay\" value=\"clay\"><span class=\"thumb\" data-indicator aria-hidden=\"true\"></span><button type=\"button\" data-value=\"clay\" aria-checked=\"true\">陶土</button><button type=\"button\" data-value=\"neutral\" aria-checked=\"false\">中性灰</button></div>";
const owns = el => el.closest('.pds[data-pds-project]')?.dataset.pdsProject === project.id;
export function mount(root=document){
  const selector = '[data-pds-theme-picker]';
  const slots = root.matches?.(selector) ? [root] : root.querySelectorAll(selector);
  for(const slot of slots){
    if(!slot.children.length && owns(slot)) slot.innerHTML=picker;
  }
  return PersonalDesign.mount(root,owns);
}
export function destroy(root=document){
  PersonalDesign.destroy(root,owns);
}
