/* Generated project entry. */
import "../dist/runtime.js";
import "../dist/results.js";
export const project = Object.freeze({"id": "handbook", "version": "0.16.0", "release": "0.16.0", "theme": "clay", "themes": ["clay", "neutral"], "materials": ["semantic-tokens", "linear-icons", "button", "field", "selection", "table", "specimen", "panel-notice", "context-actions", "checkbox", "disclosure", "overlay-panel", "page-layouts", "switch", "effect-04", "effect-18", "effect-47", "effect-60", "effect-62"], "assets": {}});
export function assetURL(role){const asset=project.assets[role];if(!asset)throw new Error("未登记素材角色："+role);return new URL(asset.path,import.meta.url).href;}
function roots(root){return [...(root.matches?.('.pds[data-pds-project="handbook"]')?[root]:[]),...root.querySelectorAll('.pds[data-pds-project="handbook"]')];}
const picker = "<div class=\"pds-content-segment\" data-pds-selection=\"segment\" aria-label=\"配色主题\"><input type=\"hidden\" data-selection-value data-default-value=\"clay\" value=\"clay\"><span class=\"thumb\" data-indicator aria-hidden=\"true\"></span><button type=\"button\" data-value=\"clay\" aria-checked=\"true\">陶土</button><button type=\"button\" data-value=\"neutral\" aria-checked=\"false\">中性灰</button></div>";
export function mount(root=document){
  roots(root).forEach(el=>{
    el.querySelectorAll('[data-pds-theme-picker]').forEach(slot=>{
      if(!slot.children.length && slot.closest('.pds[data-pds-project]')===el) slot.innerHTML=picker;
    });
    window.PersonalDesign.mount(el);
  });
  return root;
}
export function destroy(root=document){roots(root).forEach(el=>window.PersonalDesign.destroy(el));}
