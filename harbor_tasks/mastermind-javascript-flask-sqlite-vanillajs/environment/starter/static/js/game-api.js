/**
 * Browser helper for Mastermind API — implement fetch calls.
 */
window.MastermindApi = window.MastermindApi || {
  baseUrl: "",
  setBaseUrl(url) {
    this.baseUrl = url || "";
  },
};
