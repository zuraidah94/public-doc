/* Development-only storage namespace. Loaded before any game code. */
(() => {
  "use strict";
  const prefix = "rk-dev:";
  for (const method of ["getItem", "setItem", "removeItem"]) {
    const original = Storage.prototype[method];
    Storage.prototype[method] = function(key, ...args) {
      return original.call(this, prefix + String(key), ...args);
    };
  }
  if (typeof IDBFactory !== "undefined") {
    for (const method of ["open", "deleteDatabase"]) {
      const original = IDBFactory.prototype[method];
      IDBFactory.prototype[method] = function(name, ...args) {
        return original.call(this, prefix + String(name), ...args);
      };
    }
  }
})();
