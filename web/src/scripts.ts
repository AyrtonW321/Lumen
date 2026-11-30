import { config, currentLead, state } from "./state";
import { $, api, copy, errorMessage, options, toast } from "./util";

interface Script { id: number; name: string; body: string; }

let scripts: Script[] = [];
let editing: number | null = null; // template being edited; null = a new one

const pick = () => $<HTMLSelectElement>("scriptPick");
const text = () => $<HTMLTextAreaElement>("scriptText");
// Opening a lead uses its main contact; "Start over" uses whoever is picked in Contacts.
let usePicked = false;
const contactId = () => (usePicked ? state.form.contact_id : null) ?? currentLead().main_contact?.id ?? null;

export async function loadScripts(keep?: number): Promise<void> {
  scripts = await api<Script[]>("/api/scripts");
  const prev = keep ?? Number(pick().value);
  options(pick(), scripts.map(s => [String(s.id), s.name] as const));
  if (scripts.some(s => s.id === prev)) pick().value = String(prev);
}

/** Fills the picked template for the open lead and its picked (or main) contact. Edits in the box are not saved. */
export async function fillScript(picked = false): Promise<void> {
  usePicked = picked;
  const lead = state.sel;
  if (lead == null || !pick().value) { text().value = ""; return; }
  const q = new URLSearchParams({ script_id: pick().value });
  const c = contactId(); if (c != null) q.set("contact_id", String(c));
  const { text: filled } = await api<{ text: string }>(`/api/leads/${lead}/script?${q}`);
  if (state.sel === lead) text().value = filled;
}

async function personalize(): Promise<void> {
  const btn = $<HTMLButtonElement>("scriptAI"), lead = state.sel;
  btn.disabled = true; btn.textContent = "Personalizing…";
  try {
    const { text: out } = await api<{ text: string }>(`/api/leads/${lead}/personalize`, { text: text().value, contact_id: contactId() });
    if (state.sel === lead) { text().value = out; toast("Script personalized from past calls"); }
  } catch (e) { toast(errorMessage(e)); }
  finally { btn.disabled = false; btn.textContent = "Personalize with AI"; }
}

function openEditor(id: number | null): void {
  editing = id;
  const s = scripts.find(x => x.id === id);
  $<HTMLInputElement>("tplName").value = s?.name ?? "";
  $<HTMLTextAreaElement>("tplBody").value = s?.body ?? "Hi {first_name}, this is {caller} from {brand}.\n\n";
  $("tplDelete").hidden = id == null;
  $("scriptEditor").hidden = false;
  $<HTMLInputElement>("tplName").focus();
}

async function saveTemplate(): Promise<void> {
  try {
    const { id } = await api<{ id: number }>("/api/scripts", {
      id: editing ?? undefined, name: $<HTMLInputElement>("tplName").value, body: $<HTMLTextAreaElement>("tplBody").value });
    await loadScripts(id);
    $("scriptEditor").hidden = true;
    toast("Template saved");
    await fillScript();
  } catch (e) { toast(errorMessage(e)); }
}

async function deleteTemplate(): Promise<void> {
  const s = scripts.find(x => x.id === editing);
  if (!s || !confirm(`Delete the "${s.name}" template? This can't be undone.`)) return;
  await api(`/api/scripts/${s.id}/delete`, {});
  $("scriptEditor").hidden = true;
  await loadScripts();
  await fillScript();
}

export function bindScripts(): void {
  $("scriptAI").hidden = $("scriptAINote").hidden = !config().ai;
  pick().addEventListener("change", () => void fillScript());
  $("scriptRefill").addEventListener("click", () => void fillScript(true));
  $("scriptCopy").addEventListener("click", () => void copy(text().value, "script"));
  $("scriptAI").addEventListener("click", () => void personalize());
  $("scriptEdit").addEventListener("click", () => openEditor(Number(pick().value) || null));
  $("scriptNew").addEventListener("click", () => openEditor(null));
  $("tplSave").addEventListener("click", () => void saveTemplate());
  $("tplDelete").addEventListener("click", () => void deleteTemplate());
  $("tplCancel").addEventListener("click", () => { $("scriptEditor").hidden = true; });
}
