type Root = Document | DocumentFragment | Element;
type Theme = 'clay' | 'neutral';
type Asset = { path: string; description?: string; crop?: string };

export const project: Readonly<{
  id: string; version: string; release: string; theme: Theme;
  themes: readonly Theme[]; materials: readonly string[]; assets: Readonly<Record<string, Asset>>;
}>;
export function assetURL(role: string): string;
/** Only mount controls belonging to this project. */
export function mount(root?: undefined): Document;
export function mount<R extends Root>(root: R): R;
export function destroy(root?: Root): void;

type Option = { value: string; label: string; disabled?: boolean };
type Context = { root: HTMLElement; signal: AbortSignal };
type Result<T> = T | PromiseLike<T>;
type Callbacks = {
  onAction?(action: string, context: Context & Record<string, unknown>): unknown;
  onQuery?(text: string, context: Context): Result<readonly Option[]>;
  onValidate?(value: string, context: Context & { input: HTMLInputElement }): Result<boolean | { valid: boolean; message?: string }>;
  onBeforeChange?(index: number, context: Context): unknown;
  onCopy?(text: string): Result<boolean>;
};
type Options = Callbacks & Record<string, unknown>;
type TableState = {
  sort: { key: string; direction: 'ascending' | 'descending' } | null | undefined;
  current: string | null; selected: string[]; count: number;
};
type TableOptions = { sort?: TableState['sort']; current?: string | null; selected?: Iterable<string> };
type Panel = {
  open(): boolean; close(reason?: string): boolean; getOpen(): boolean;
  getBusy(): boolean; run(action: string): Promise<boolean>;
};
type Task = { run(): Promise<boolean>; cancel(): boolean; getBusy(): boolean };

/** Common controls. A material must be included in the project before use. */
export interface Controls {
  search: { clear(): void };
  theme: { getValue(): string | undefined; setTheme(theme: Theme, save?: boolean): boolean };
  selection: {
    getValue(): string | undefined; refresh(): void;
    select(value: string | HTMLElement, focus?: boolean, notify?: boolean): boolean;
  };
  disclosure: { getOpen(): boolean; setOpen(open: boolean, immediate?: boolean): false | void; toggle(): false | void };
  sidebar: { reset(): void };
  'title-scroll': { refresh(): void };
  'copy-feedback': { copy(text: string): Promise<boolean> };
  'copy-button': { copy(): Promise<boolean>; cancel(): boolean; setText(value: string): boolean };
  table: { refresh(next?: TableOptions): TableState; getState(): TableState };
  overlay: Panel;
  anchored: Panel & { refresh(): void; measure(): void };
  toast: {
    show(text: string, options?: { duration?: number }): boolean;
    close(): false | void; getOpen(): boolean; getDuration(): number;
  };
  'loading-button': Task;
  skeleton: Task & { load(): Promise<boolean>; setText(text: string): boolean; setNode(node: Node): boolean; getLoaded(): boolean };
  'notification-badge': { getCount(): number; setCount(count: number, options?: { animate?: boolean }): boolean };
  'validation-field': { validate(): Promise<boolean>; getValue(): string; clearError(): boolean; cancel(): boolean };
  autocomplete: {
    query(value?: string): Promise<boolean>; close(): boolean; cancel(): boolean;
    getValue(): string; getSelectedValue(): string; setItems(data: readonly Option[]): boolean;
  };
}
export type Controller<K extends string = string> = { destroy(): void } & (K extends keyof Controls ? Controls[K] : unknown);

type Scope = {
  readonly alive: boolean;
  cleanup(fn: () => void): void;
  on(target: EventTarget, type: string, listener: EventListenerOrEventListenerObject, options?: boolean | AddEventListenerOptions): void;
  observe(observer: MutationObserver, target: Node, options: MutationObserverInit): MutationObserver;
  observe(observer: ResizeObserver, target: Element, options?: ResizeObserverOptions): ResizeObserver;
  observe(observer: IntersectionObserver, target: Element): IntersectionObserver;
  animate(target: Element, frames: Keyframe[] | PropertyIndexedKeyframes, options?: number | KeyframeAnimationOptions): Animation;
  timeout(fn: () => void, ms: number): number;
  cancelTimer(id: number): void;
  frame(fn: FrameRequestCallback): number;
  cancelFrame(id: number): void;
  requestAction(root: HTMLElement, options: Callbacks, action: string, signal: AbortSignal, fields?: object): Promise<unknown> | undefined;
  destroy(): void;
};
type Finding = { id: string; control: string; reason: string };
type Exposure = { state: 'full' | 'partial' | 'outside' | 'blocked' | 'hidden'; centerHit: boolean; enabled: boolean };
type Accepts = (element: Element) => boolean;

export const PersonalDesign: {
  readonly version: string;
  readonly release: string;
  mount(root?: undefined, accepts?: Accepts): Document;
  mount<R extends Root>(root: R, accepts?: Accepts): R;
  destroy(root?: Root, accepts?: Accepts): void;
  register(kind: string, selector: string, factory: (element: HTMLElement, ctx: Scope, options: Options) => object | void): void;
  create<K extends string>(kind: K, element: Element, options?: K extends 'table' ? TableOptions : Options): Controller<K>;
  get<K extends string>(element: Element | null, kind: K): Controller<K> | undefined;
  uniqueId(element: Element, prefix: string): string;
  message(element: Element, key: string, fallback: string, values?: Record<string, string | number>): string;
  reduced(): boolean;
  copy(text: string, button?: HTMLElement): Promise<boolean>;
  replay(element: HTMLElement, className?: string): void;
  setVisible(element: HTMLElement | null, visible: boolean, options?: { focus?: HTMLElement }): void;
  /** Available only after installing the separate library inspector. */
  checkReady?: Promise<boolean>;
  checkGeometry?(root?: Root, cases?: string | readonly string[] | null): {
    checked: number; matched: string[]; continuousCorners: boolean;
    pending: string[]; issues: Finding[]; warnings: Finding[];
  };
  measureView?(selectors?: { items?: string; actions?: string; text?: string }, root?: Root): {
    width: number; height: number; focus: Exposure | null; actions?: Exposure[];
    items?: Record<'total' | Exposure['state'], number>;
    text?: { blocks: number; lines: number; characters: number };
  };
};
