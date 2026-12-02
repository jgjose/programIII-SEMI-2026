"use strict";

const API_URL = "/api/convertir";
const form = document.getElementById("formConverter");
const inputValue = document.getElementById("inputValue");
const inputUnit = document.getElementById("inputUnit");
const originSelect = document.getElementById("originSelect");
const unitSelect = document.getElementById("unitSelect");
const modelName = document.getElementById("modelName");
const methodLabel = document.getElementById("methodLabel");
const resultMethod = document.getElementById("resultMethod");
const btnConvertir = document.getElementById("btnConvertir");
const btnText = document.getElementById("btnText");
const btnSpinner = document.getElementById("btnSpinner");
const resultPanel = document.getElementById("resultPanel");
const emptyState = document.getElementById("emptyState");
const resultValue = document.getElementById("resultValue");
const resultUnit = document.getElementById("resultUnit");
const cmpCelsius = document.getElementById("cmpCelsius");
const cmpInputUnit = document.getElementById("cmpInputUnit");
const cmpFormula = document.getElementById("cmpFormula");
const formulaUnit = document.getElementById("formulaUnit");
const errorBadge = document.getElementById("errorBadge");
const errorPanel = document.getElementById("errorPanel");
const errorMsg = document.getElementById("errorMsg");
const historialCard = document.getElementById("historialCard");
const historialBody = document.getElementById("historialBody");
const btnLimpiar = document.getElementById("btnLimpiar");
let historial = [];

const units = {
    celsius: { symbol: "°C", label: "Celsius" },
    fahrenheit: { symbol: "°F", label: "Fahrenheit" },
    kelvin: { symbol: "K", label: "Kelvin" }
};
function fmt(value) { return Number(value).toFixed(4).replace(/\.?0+$/, "") || "0"; }
function difference(a, b) { return Math.abs(a - b); }
function setLoading(loading) {
    btnConvertir.disabled = loading;
    btnText.classList.toggle("d-none", loading);
    btnSpinner.classList.toggle("d-none", !loading);
}
function showError(message) {
    errorMsg.textContent = message;
    errorPanel.classList.remove("d-none");
    resultPanel.classList.add("d-none");
    emptyState.classList.add("d-none");
}
function hideError() { errorPanel.classList.add("d-none"); errorMsg.textContent = ""; }
function updateControls() {
    const origin = originSelect.value;
    const target = unitSelect.value;
    inputUnit.textContent = units[origin].symbol;
    if (target === "celsius") {
        modelName.textContent = "No requiere modelo";
        methodLabel.textContent = "MÉTODO ACTIVO";
    } else {
        modelName.textContent = target === "fahrenheit" ? "modelo_f.h5" : "modelo_k.h5";
        methodLabel.textContent = "MODELO ACTIVO";
    }
    resultPanel.classList.add("d-none");
    emptyState.classList.remove("d-none");
    hideError();
}
function showResult(data) {
    const delta = difference(data.resultado, data.formula_referencia);
    resultValue.textContent = fmt(data.resultado);
    resultUnit.textContent = data.simbolo;
    cmpCelsius.textContent = fmt(data.valor_entrada);
    cmpInputUnit.textContent = data.simbolo_origen;
    cmpFormula.textContent = fmt(data.formula_referencia);
    formulaUnit.textContent = data.simbolo;
    resultMethod.textContent = data.metodo.toUpperCase();
    errorBadge.textContent = `${fmt(delta)} ${data.simbolo}`;
    errorBadge.className = delta < 0.01 ? "error-value good" : delta < 0.5 ? "error-value medium" : "error-value high";
    resultPanel.classList.remove("d-none");
    emptyState.classList.add("d-none");
}
async function fetchConversion(valor, origen, destino) {
    const response = await fetch(API_URL, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ valor, origen, destino })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Error HTTP ${response.status}`);
    return data;
}
function addHistory(data) {
    historial.unshift({ ...data, diferencia: difference(data.resultado, data.formula_referencia) });
    if (historial.length > 10) historial.pop();
    renderHistory();
    historialCard.classList.remove("d-none");
}
function renderHistory() {
    historialBody.innerHTML = historial.map(item => `
    <tr><td>${fmt(item.valor_entrada)} ${item.simbolo_origen}</td>
    <td>${units[item.origen].label} → ${units[item.destino].label}</td>
    <td>${fmt(item.resultado)} ${item.simbolo}</td>
    <td>${fmt(item.formula_referencia)} ${item.simbolo}</td>
    <td>${fmt(item.diferencia)} ${item.simbolo}</td></tr>`).join("");
}
function clearHistory() { historial = []; historialBody.innerHTML = ""; historialCard.classList.add("d-none"); }

originSelect.addEventListener("change", updateControls);
unitSelect.addEventListener("change", updateControls);
inputValue.addEventListener("input", () => {
    resultPanel.classList.add("d-none"); emptyState.classList.remove("d-none"); hideError();
});
form.addEventListener("submit", async event => {
    event.preventDefault(); hideError();
    if (!form.checkValidity()) { form.reportValidity(); return; }
    const value = Number(inputValue.value);
    if (!Number.isFinite(value)) { showError("Escribe una temperatura numérica válida."); return; }
    setLoading(true);
    try {
        const data = await fetchConversion(value, originSelect.value, unitSelect.value);
        showResult(data); addHistory(data);
    } catch (error) {
        showError(error instanceof TypeError
            ? "No se pudo conectar con el servidor. Ejecuta server.py y vuelve a intentarlo."
            : error.message);
    } finally { setLoading(false); }
});
btnLimpiar.addEventListener("click", clearHistory);
