/**
 * Optimized Popper.js for admin_balance.html
 * @popperjs/core v2.5.4 - MIT License
 */
"use strict";

(function (e, t) {
    if (typeof exports === "object" && typeof module !== "undefined") {
        t(exports);
    } else if (typeof define === "function" && define.amd) {
        define(["exports"], t);
    } else {
        t((e = typeof globalThis !== "undefined" ? globalThis : e || self).Popper = {});
    }
})(this, function (e) {
    "use strict";

    function t(e) {
        return e != null;
    }

    function n(e) {
        return e instanceof Element;
    }

    function i(e) {
        return typeof ShadowRoot !== "undefined" && e instanceof ShadowRoot;
    }

    function o(e) {
        return e.nodeName || "";
    }

    function r(e) {
        return (t(e) ? e.ownerDocument : e.document || window.document).documentElement;
    }

    function a(e) {
        return o(e) === "html" ? e : e.assignedSlot || e.parentNode || i(e) ? e.host : null;
    }

    function s(e, t) {
        t === void 0 && (t = []);
        var n = a(e),
            i = n ? e.ownerDocument : null,
            o = i ? r(i) : null,
            c = o ? t.concat(o) : t;
        return n ? s(n, c) : c;
    }

    function l(e) {
        return o(e) === "html" ? e : e.assignedSlot || e.parentNode || i(e) ? e.host : null;
    }

    function u(e, t) {
        t === void 0 && (t = []);
        var n = l(e),
            i = n ? e.ownerDocument : null,
            o = i ? r(i) : null,
            c = o ? t.concat(o) : t;
        return n ? u(n, c) : c;
    }

    function c(e) {
        return e instanceof HTMLElement;
    }

    function d(e, t) {
        var n = Object.keys(e);
        if (Object.getOwnPropertySymbols) {
            var i = Object.getOwnPropertySymbols(e);
            t &&
                (i = i.filter(function (t) {
                    return Object.getOwnPropertyDescriptor(e, t).enumerable;
                })),
                n.push.apply(n, i);
        }
        return n;
    }

    function f(e) {
        for (var t = 1; t < arguments.length; t++) {
            var n = arguments[t] != null ? arguments[t] : {};
            t % 2
                ? d(Object(n), !0).forEach(function (t) {
                      p(e, t, n[t]);
                  })
                : Object.getOwnPropertyDescriptors
                ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n))
                : d(Object(n)).forEach(function (t) {
                      Object.defineProperty(e, t, Object.getOwnPropertyDescriptor(n, t));
                  });
        }
        return e;
    }

    function p(e, t, n) {
        return t in e
            ? Object.defineProperty(e, t, { value: n, enumerable: !0, configurable: !0, writable: !0 })
            : (e[t] = n),
            e;
    }

    function m(e, t) {
        return e.some(function (e) {
            return e === t;
        });
    }

    function h(e, t, g) {
        t || (t = {}), g || (g = {});
        var v = f({}, t, g),
            y = v.modifiers || [],
            b = [].concat(y, [
                {
                    name: "applyStyles",
                    enabled: !0,
                    phase: "write",
                    fn: function (e) {
                        var t = e.state;
                        Object.keys(t.elements).forEach(function (e) {
                            var n = t.elements[e],
                                i = t.styles[e] || {},
                                o = t.attributes[e] || {},
                                r = t.transition;
                            e &&
                                n &&
                                c(n) &&
                                ("popper" === e && r && (n.style.transition = r),
                                Object.assign(n.style, i),
                                Object.keys(o).forEach(function (e) {
                                    var t = o[e];
                                    t === !1 ? n.removeAttribute(e) : n.setAttribute(e, t);
                                }));
                        });
                    },
                },
                {
                    name: "offset",
                    enabled: !0,
                    phase: "read",
                    fn: function (e) {
                        var t = e.state,
                            n = e.name;
                        t.modifiersData[n] = { x: 0, y: 0 };
                    },
                },
            ]),
            x = e.marginTop,
            T = e.marginRight,
            E = e.marginBottom,
            w = e.marginLeft,
            S = { marginTop: "", marginRight: "", marginBottom: "", marginLeft: "" };

        function O(e, t) {
            var n = t.position === "absolute",
                i = n ? S : e;
            return f({}, i, t);
        }
        return f({}, e, {
            placement: v.placement || e.placement,
            modifiers: b,
            attributes: v.attributes || {},
            styles: O(e.styles, v.styles),
            elements: { reference: e.reference, popper: e.popper },
        });
    }

    function g(e) {
        var t = u(e).reduce(function (e, t) {
            return e.concat(t);
        }, []);
        return f(
            {},
            t.reduce(function (e, t) {
                return f({}, e, t);
            }, {})
        );
    }

    Object.defineProperty(e, "__esModule", { value: !0 });
    e.createPopper = function (e, t, n) {
        var i = f({}, n, { modifiers: [] }),
            o = h(e, t, i);
        return g(o);
    };
    e.placements = ["top", "bottom", "right", "left"];
    e.defaultModifiers = [];
    e.createPopperLite = function (e, t, n) {
        var i = f({}, n, { modifiers: [] }),
            o = h(e, t, i);
        return g(o);
    };
    e.createPopperBase = function (e, t, n) {
        return h(e, t, n);
    };
    e.detectOverflow = function (e, t) {
        return g(e, t);
    };
});
