// This script will be injected into the page to spoof fingerprint properties.

(() => {
    const SPOOF_DATA = /*{{SPOOF_DATA}}*/{}; // This placeholder is replaced by Python
    const { webgl_vendor, webgl_renderer } = SPOOF_DATA;

    // Spoof WebGL
    if (webgl_vendor && webgl_renderer) {
        const getParameter = HTMLCanvasElement.prototype.getContext('webgl').getParameter;
        const getParameterProxy = new Proxy(getParameter, {
            apply: function(target, self, args) {
                // UNMASKED_VENDOR_WEBGL
                if (args[0] === 37445) {
                    return webgl_vendor;
                }
                // UNMASKED_RENDERER_WEBGL
                if (args[0] === 37446) {
                    return webgl_renderer;
                }
                return Reflect.apply(target, self, args);
            }
        });

        const getContext = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function(type, ...args) {
            const context = getContext.apply(this, [type, ...args]);
            if (type === 'webgl' || type === 'webgl2') {
                Object.defineProperty(context, 'getParameter', {
                    value: getParameterProxy,
                    writable: false,
                    configurable: true
                });
            }
            return context;
        };
    }

    // Spoof Canvas
    const toDataURL = HTMLCanvasElement.prototype.toDataURL;
    HTMLCanvasElement.prototype.toDataURL = function() {
        const ctx = this.getContext('2d');
        // Add some noise to the canvas to make it unique
        const text = 'browser.fingerprint.unique.id.' + Math.random();
        ctx.textBaseline = 'top';
        ctx.font = '14px Arial';
        ctx.textBaseline = 'alphabetic';
        ctx.fillStyle = 'rgb(255, 255, 255)';
        ctx.fillText(text, 2, 12);
        return toDataURL.apply(this, arguments);
    };

    // Spoof WebRTC
    if (navigator && navigator.mediaDevices) {
        const enumerateDevices = navigator.mediaDevices.enumerateDevices;
        navigator.mediaDevices.enumerateDevices = async function() {
            // Return an empty list to prevent device enumeration
            return [];
        };
    }

})();
