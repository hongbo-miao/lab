import fastifyPlugin from 'fastify-plugin';
import helmet from 'helmet';
import lodashUniq from 'lodash.uniq';
import config from '../../config.js';
import isProduction from '../../shared/utils/isProduction.js';
import createCSPNonce from '../utils/createCSPNonce.js';

const CSP_CONNECT_SRC = isProduction() ? config.productionCspConnectSrc : config.developmentCspConnectSrc;
const CSP_REPORT_URI = isProduction() ? config.reportUri.cspReportURI : '/api/violation/report-csp-violation';

type Options = {
  cspConnectSrc?: ReadonlyArray<string>;
  cspReportURI?: string;
};

const helmetPlugin = fastifyPlugin<Options>(
  async (app, { cspConnectSrc = CSP_CONNECT_SRC, cspReportURI = CSP_REPORT_URI }) => {
    const setSecurityHeaders = helmet({
      // Set header 'Content-Security-Policy'
      contentSecurityPolicy: {
        directives: {
          /* Fetch directives */
          connectSrc: lodashUniq([
            "'self'",

            // Sentry
            'https://o379185.ingest.sentry.io',

            ...cspConnectSrc,
          ]),
          defaultSrc: ["'none'"],
          fontSrc: lodashUniq(["'self'", 'data:']),
          imgSrc: lodashUniq([
            "'self'",
            'data:',

            // Favicon on bare domain
            'https://hongbomiao.com',
          ]),
          manifestSrc: ["'self'"],
          mediaSrc: ["'self'"],
          objectSrc: ["'none'"],
          scriptSrc: lodashUniq([
            /* Content Security Policy Level 3 */
            "'strict-dynamic'",
            () => `'nonce-${createCSPNonce()}'`,

            /* Content Security Policy Level 2 (backward compatible) */
            "'self'",

            // Cloudflare Browser Insights
            'https://static.cloudflareinsights.com',

            // Workbox
            'https://storage.googleapis.com',
          ]),
          styleSrc: ["'self'"],

          /* Document directives */
          baseUri: ["'none'"],
          /*
           * To disallow all plugins, the object-src directive should be set to 'none' which will disallow plugins.
           * The plugin-types directive is only used if you are allowing plugins with object-src at all.
           * pluginTypes: [],
           */
          sandbox: ['allow-popups', 'allow-same-origin', 'allow-scripts'],

          /* Navigation directives */
          formAction: ["'none'"],
          frameAncestors: ["'none'"],

          /* Reporting directives */
          reportUri: cspReportURI,

          /* Other directives */
          /*
           * The upgrade-insecure-requests directive is evaluated before block-all-mixed-content and if it is set,
           * the latter is effectively a no-op. It is recommended to set either directive, but not both,
           * unless you want to force HTTPS on older browsers that do not force it after a redirect to HTTP.
           * blockAllMixedContent: [],
           */
          upgradeInsecureRequests: [],
        },
      },

      // Set header 'Referrer-Policy: no-referrer'
      referrerPolicy: {
        policy: 'no-referrer',
      },

      // Set header 'Strict-Transport-Security: max-age=31536000; includeSubDomains; preload'
      hsts: {
        // Must be at least 1 year to be approved
        maxAge: 31536000,

        // Must be enabled to be approved
        includeSubDomains: true,
        preload: true,
      },

      // Set header 'X-Content-Type-Options: nosniff'
      noSniff: undefined,

      // Set header 'X-DNS-Prefetch-Control: off'
      dnsPrefetchControl: {
        allow: false,
      },

      // Set header 'X-Download-Options: noopen'
      ieNoOpen: undefined,

      // Set header 'X-Frame-Options: DENY'
      frameguard: {
        action: 'deny',
      },

      // Set header 'X-Permitted-Cross-Domain-Policies: none'
      permittedCrossDomainPolicies: {
        permittedPolicies: 'none',
      },

      // Remove header 'X-Powered-By'
      hidePoweredBy: undefined,

      // Set header 'X-XSS-Protection: 0'
      xssFilter: undefined,
    });

    app.addHook('onRequest', (request, reply, done) => {
      setSecurityHeaders(request.raw, reply.raw, (err) => done(err as Error | undefined));
    });
  },
);

export default helmetPlugin;
