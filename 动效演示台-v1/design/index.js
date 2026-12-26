/* Generated project entry. */
import { PersonalDesign } from "../../个人设计系统/dist/runtime.js";
import "../../个人设计系统/dist/overlay.js";
import "../../个人设计系统/dist/anchored.js";
import "../../个人设计系统/dist/toast.js";
import "../../个人设计系统/dist/compositions.js";
import "../../个人设计系统/dist/scroll.js";
import "../../个人设计系统/dist/continuous.js";
import "../../个人设计系统/dist/carousel.js";
import "../../个人设计系统/dist/surfaces.js";
import "../../个人设计系统/dist/pointer.js";
import "../../个人设计系统/dist/reveals.js";
import "../../个人设计系统/dist/cursor.js";
import "../../个人设计系统/dist/timing.js";
import "../../个人设计系统/dist/shared-object.js";
import "../../个人设计系统/dist/results.js";
import "../../个人设计系统/dist/text-effects.js";
import "../../个人设计系统/dist/list-gestures.js";
import "../../个人设计系统/dist/media-gestures.js";
import "../../个人设计系统/dist/forms.js";
import "../../个人设计系统/dist/infinite.js";
import "../../个人设计系统/dist/steps.js";
import "../../个人设计系统/dist/refresh.js";
import "../../个人设计系统/dist/table.js";
import "../../个人设计系统/dist/actions.js";
export { PersonalDesign };
if (typeof window !== "undefined") window.PersonalDesign ??= PersonalDesign;
if (typeof window !== 'undefined') {
  const { hostname, pathname, search } = window.location;
  const inspect = new URLSearchParams(search).get('pds-check');
  if (inspect === '1' || (inspect === null && (
      ['localhost', '127.0.0.1', '[::1]'].includes(hostname) || pathname.endsWith('/design/reference.html')))) {
    const inspector = "../../个人设计系统/dist/check-geometry.js";
    PersonalDesign.checkReady = import(/* @vite-ignore */ /* webpackIgnore: true */ inspector)
      .then(({installGeometry}) => installGeometry(PersonalDesign),
            error => { console.warn('本地几何自检未加载', error); return false; });
  }
}
export const project = Object.freeze({"id": "motion-lab", "version": "0.18.0", "release": "0.18.0", "theme": "clay", "themes": ["clay", "neutral"], "materials": ["semantic-tokens", "linear-icons", "button", "field", "selection", "table", "specimen", "panel-notice", "context-actions", "checkbox", "disclosure", "overlay-panel", "page-layouts", "switch", "effect-01", "effect-02", "effect-03", "effect-04", "effect-05", "effect-06", "effect-07", "effect-08", "effect-09", "effect-10", "effect-11", "effect-12", "effect-13", "effect-14", "effect-15", "effect-16", "effect-17", "effect-18", "effect-19", "effect-20", "effect-21", "effect-22", "effect-23", "effect-24", "effect-25", "effect-26", "effect-27", "effect-28", "effect-29", "effect-30", "effect-31", "effect-32", "effect-33", "effect-34", "effect-35", "effect-36", "effect-37", "effect-38", "effect-39", "effect-40", "effect-41", "effect-42", "effect-43", "effect-44", "effect-45", "effect-46", "effect-47", "effect-48", "effect-49", "effect-50", "effect-51", "effect-52", "effect-53", "effect-54", "effect-55", "effect-56", "effect-57", "effect-58", "effect-59", "effect-60", "effect-61", "effect-62", "effect-63", "effect-64", "effect-65", "effect-66", "effect-67", "effect-68", "effect-69", "effect-70", "effect-71", "effect-72", "effect-73"], "assets": {}});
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
