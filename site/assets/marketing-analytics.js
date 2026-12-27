/* Public marketing page analytics only. No network until an explicit opt-in. */
(() => {
  'use strict';
  const measurementId = 'G-ZCKF8JLR8J'; // Capa public Web stream, www.heycapa.com.
  const paths = ["/", "/ko/", "/ja/", "/zh-hans/", "/zh-hant/", "/es/", "/fr/", "/de/", "/pt-br/"];
  const origin = "https://www.heycapa.com";
  const form = document.querySelector('[data-marketing-analytics]');
  if (!form || !/^G-[A-Z0-9]+$/.test(measurementId || '') || location.origin !== origin ||
      !paths.includes(location.pathname) || location.search || location.hash) return;
  const button = form.querySelector('input[type=checkbox]');
  if (!button) return;
  form.hidden = false;
  button.checked = false;
  let started = false;
  const denied = { analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' };
  button.addEventListener('change', () => {
    if (!button.checked) {
      if (started) {
        window['ga-disable-' + measurementId] = true;
        location.reload(); // Discard the loaded tag; next visit always starts off.
      }
      return;
    }
    if (started || location.origin !== origin || !paths.includes(location.pathname) || location.search || location.hash) return;
    started = true;
    window.dataLayer = window.dataLayer || [];
    function gtag() { window.dataLayer.push(arguments); }
    gtag('consent', 'default', denied);
    gtag('consent', 'update', { ...denied, analytics_storage: 'granted' });
    gtag('set', { page_location: origin + location.pathname, page_referrer: '',
      allow_google_signals: false, allow_ad_personalization_signals: false,
      allow_enhanced_conversions: false, ads_data_redaction: true, url_passthrough: false,
      ignore_referrer: true, cookie_domain: 'none', cookie_path: location.pathname,
      cookie_flags: 'Secure;SameSite=Lax', cookie_expires: 0 });
    gtag('js', new Date());
    gtag('config', measurementId, { send_page_view: false });
    gtag('event', 'page_view', { send_to: measurementId, page_location: origin + location.pathname, page_referrer: '' });
    const script = document.createElement('script');
    script.async = true;
    script.referrerPolicy = 'no-referrer';
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(measurementId);
    document.head.append(script);
  });
})();
