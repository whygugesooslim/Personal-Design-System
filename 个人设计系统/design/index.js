/* Generated project entry. */
import "../dist/runtime.js";
export const project = Object.freeze({"id": "handbook", "version": "0.9.2", "release": "0.9.2", "materials": ["semantic-tokens", "linear-icons", "button", "field", "selection", "table", "specimen", "panel-notice", "context-actions", "checkbox", "disclosure", "overlay-panel", "page-layouts", "switch"], "assets": {}});
export function assetURL(role){const asset=project.assets[role];if(!asset)throw new Error("未登记素材角色："+role);return new URL(asset.path,import.meta.url).href;}
function roots(root){return [...(root.matches?.('.pds[data-pds-project="handbook"]')?[root]:[]),...root.querySelectorAll('.pds[data-pds-project="handbook"]')];}
export function mount(root=document){roots(root).forEach(el=>window.PersonalDesign.mount(el));return root;}
export function destroy(root=document){roots(root).forEach(el=>window.PersonalDesign.destroy(el));}
