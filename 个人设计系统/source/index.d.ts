type Root = Document | DocumentFragment | Element;
type Theme = 'clay' | 'dark';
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
type ItemValue = string | number;
type TableState = {
  sort: { key: string; direction: 'ascending' | 'descending' } | null | undefined;
  current: string | null; selected: string[]; count: number;
};
type TableOptions = { sort?: TableState['sort']; current?: ItemValue | null; selected?: Iterable<ItemValue> };
type ControlOptions = {
  table: TableOptions;
  sidebar: { drawer?: HTMLElement };
  'scroll-reveal': { forceFallback?: boolean };
};
type Panel = {
  open(): boolean; close(reason?: string): boolean; getOpen(): boolean;
  getBusy(): boolean; run(action: string): Promise<boolean>;
};
type Task = { run(): Promise<boolean>; cancel(): boolean; getBusy(): boolean };
type Counter = {
  setValue(value: number, options?: { animate?: boolean; start?: number }): boolean;
  getValue(): number; getTarget(): number; replay(): boolean; cancel(): void;
};
type Replay = { replay(): boolean; cancel(): boolean };
type Sequence = Replay & { getState(): 'idle' | 'playing' | 'settled' };
type TextEffect = Replay & { setText(text: string): boolean; getText(): string; getPlaying(): boolean };
type Material = { setActive(value: boolean): boolean; getActive(): boolean };
type FeedItem = { value: string; label: string; text?: string; content?: string; node?: Node };

/** Common controls. A material must be included in the project before use. */
export interface Controls {
  search: { clear(): void };
  theme: { getValue(): Theme | undefined; setTheme(theme: Theme, save?: boolean): boolean };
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
  reorder: {
    getOrder(): string[];
    setOrder(values: readonly ItemValue[], reason?: string, value?: ItemValue | null): boolean;
    reset(): boolean; cancel(): void;
  };
  stack: {
    getOrder(): string[]; advance(direction?: number, reason?: string): boolean;
    getBusy(): boolean; reset(): boolean;
  };
  swipe: {
    getOrder(): string[]; open(value: ItemValue, on?: boolean): boolean; close(): boolean;
    remove(value: ItemValue): Promise<boolean>; restore(value: ItemValue): boolean;
    syncRemoved(values: readonly ItemValue[]): boolean; getBusy(): boolean; cancel(): void;
  };
  overlay: Panel;
  anchored: Panel & { refresh(): void; measure(): void };
  command: { filter(): false | void; getQuery(): string };
  lightbox: {
    load(index: number): boolean; open(index?: number): boolean | undefined;
    close(): boolean | undefined; getIndex(): number;
  };
  fab: { open(): boolean; close(): boolean; getOpen(): boolean; getBusy(): boolean; run(action: string): Promise<boolean> };
  toast: {
    show(text: string, options?: { duration?: number }): boolean;
    close(): false | void; getOpen(): boolean; getDuration(): number;
  };
  'loading-button': Task;
  skeleton: Task & {
    load(): Promise<boolean>; setText(text: string): boolean; setContent(text: string): boolean;
    setNode(node: Node): boolean; getLoaded(): boolean;
  };
  confetti: Task & { celebrate(): boolean };
  'count-up': Counter;
  'progress-ring': Counter;
  'notification-badge': { getCount(): number; setCount(count: number, options?: { animate?: boolean }): boolean };
  'floating-field': { getValue(): string; setValue(value: string): boolean };
  'password-strength': { getLevel(): number; setLevel(level: number, description?: string): boolean };
  'validation-field': { validate(): Promise<boolean>; getValue(): string; clearError(): boolean; cancel(): boolean };
  autocomplete: {
    query(value?: string): Promise<boolean>; close(): boolean; cancel(): boolean;
    getValue(): string; getSelectedValue(): string; setItems(data: readonly Option[]): boolean;
  };
  stepper: {
    getIndex(): number; setIndex(index: number): boolean; next(): Promise<boolean>; previous(): Promise<boolean>;
    cancel(): boolean; measure(): boolean;
  };
  infinite: {
    load(): Promise<boolean>; reset(items: readonly FeedItem[], options?: { cursor?: string; done?: boolean }): boolean;
    getValues(): string[]; getCursor(): string; getDone(): boolean; getBusy(): boolean;
  };
  refresh: { refresh(): Promise<boolean>; getBusy(): boolean; cancel(): void };
  like: { getLiked(): boolean; setLiked(value: boolean, options?: { animate?: boolean; reason?: string }): boolean };
  compare: { getValue(): number; setValue(value: number): boolean };
  carousel: {
    measure(): boolean; next(): boolean; previous(): boolean; goTo(value: ItemValue): boolean;
    getIndex(): number; getValue(): string | null;
  };
  continuous: {
    measure(): boolean; setOffscreen(value: boolean): void; pause(): boolean; resume(): boolean;
    getPaused(): boolean; getDistances(): number[];
  };
  'scroll-story': { measure(): void; getValue(): string | null; getIndex(): number };
  'scroll-progress': { measure(): void; getValue(): number };
  'scroll-header': { measure(): void; getState(): { max: number; y: number; hidden: boolean; shrink: boolean } };
  'scroll-reveal': { getMode(): 'native' | 'fallback' | 'static' };
  parallax: { measure(): void; getRange(): number };
  'sticky-actions': { run(action: string): Promise<boolean>; measure(): boolean; getBusy(): boolean };
  'material-reveals': Material;
  'material-surfaces': Material & { setPaused(value: boolean): boolean; getPaused(): boolean };
  'shared-object': {
    setOpen(open: boolean, options?: { focus?: boolean }): boolean;
    open(): boolean; close(): boolean; toggle(): boolean; getOpen(): boolean;
  };
  'easing-compare': Sequence;
  'spring-drop': Sequence;
  'stagger-reveal': Sequence;
  'ripple-button': { pulse(x?: number, y?: number): boolean; cancel(): boolean };
  'text-scramble': TextEffect;
  typewriter: TextEffect;
  'masked-lines': Replay;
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
type EdgeCut = { by: 'viewport' | 'container'; px: number };
type ViewCut = {
  kind: 'items' | 'actions' | 'text'; index: number; line?: number;
  top: number; height: number; inside: number; topCut?: EdgeCut; bottomCut?: EdgeCut;
};
type Accepts = (element: Element) => boolean;

export const PersonalDesign: {
  readonly version: string;
  readonly release: string;
  mount(root?: undefined, accepts?: Accepts): Document;
  mount<R extends Root>(root: R, accepts?: Accepts): R;
  destroy(root?: Root, accepts?: Accepts): void;
  register(kind: string, selector: string, factory: (element: HTMLElement, ctx: Scope, options: Options) => object | void): void;
  create<K extends string>(kind: K, element: Element, options?: K extends keyof ControlOptions ? ControlOptions[K] : Options): Controller<K>;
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
    /** One-based match/line numbers. Rounded CSS pixels inside vertical bounds, not occlusion. */
    cuts: ViewCut[]; uncertain?: boolean;
    items?: Record<'total' | Exposure['state'], number>;
    text?: { blocks: number; lines: number; characters: number };
  };
};
