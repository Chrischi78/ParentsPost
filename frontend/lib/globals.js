import { apiGlobals } from "./api.js";
import { domGlobals } from "./dom.js";
import { formatGlobals } from "./format.js";
import { i18nGlobals } from "./i18nGlobals.js";
import { selectionGlobals } from "./selection.js";
import { shellGlobals } from "./shell.js";
import { storeGlobals } from "./store.js";

window.ParentsPostI18n = i18nGlobals();
window.ParentsPostApi = apiGlobals();
window.ParentsPostFormat = formatGlobals();
window.ParentsPostDom = domGlobals();
window.ParentsPostShell = shellGlobals();
window.ParentsPostStore = storeGlobals();
window.ParentsPostSelection = selectionGlobals();
