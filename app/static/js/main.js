/* Rescatadores de Tareas: JS vanilla, sin dependencias ni analítica.
   No se registran datos personales en consola. */
(function () {
  'use strict';

  /* ---------- Menú móvil ---------- */
  var toggle = document.getElementById('nav-toggle');
  var menu = document.getElementById('nav-menu');

  if (toggle && menu) {
    var iconOpen = toggle.querySelector('[data-icon="open"]');
    var iconClose = toggle.querySelector('[data-icon="close"]');
    var desktop = window.matchMedia('(min-width: 1024px)');

    var setMenu = function (open, returnFocus) {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
      menu.classList.toggle('hidden', !open);
      if (iconOpen) iconOpen.classList.toggle('hidden', open);
      if (iconClose) iconClose.classList.toggle('hidden', !open);
      if (!open && returnFocus) toggle.focus();
    };

    toggle.addEventListener('click', function () {
      setMenu(toggle.getAttribute('aria-expanded') !== 'true');
    });
    menu.addEventListener('click', function (e) {
      if (e.target.closest('a')) setMenu(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') setMenu(false, true);
    });
    var onViewport = function () { if (desktop.matches) setMenu(false); };
    if (desktop.addEventListener) desktop.addEventListener('change', onViewport);
  }

  /* ---------- Mostrar / ocultar contraseña ---------- */
  var pwToggle = document.getElementById('password-toggle');
  var pwInput = document.getElementById('signup-password');
  if (pwToggle && pwInput) {
    pwToggle.addEventListener('click', function () {
      var show = pwInput.type === 'password';
      pwInput.type = show ? 'text' : 'password';
      pwToggle.textContent = show ? 'Ocultar' : 'Mostrar';
      pwToggle.setAttribute('aria-pressed', String(show));
      pwToggle.setAttribute('aria-label', show ? 'Ocultar contraseña' : 'Mostrar contraseña');
    });
  }

  /* ---------- Formularios ---------- */
  var FIELD_MSG = {
    name: 'Escribe tu nombre para que sepamos cómo llamarte.',
    email: 'Ese correo no parece válido. Revisa que tenga el formato nombre@dominio.com.',
    consent: 'Necesitamos tu consentimiento para guardar tus datos; sin él no podemos registrarte.',
    password: 'La contraseña debe tener al menos 8 caracteres.'
  };
  var GENERIC = 'Algo falló de nuestro lado y no pudimos guardar tus datos. Inténtalo de nuevo en unos minutos.';
  var TOO_MANY = 'Demasiados intentos seguidos. Espera un momento y vuelve a intentarlo.';
  var UNAVAILABLE = 'El servicio no está disponible por ahora. Inténtalo más tarde; tus datos no se guardaron.';
  var COPY = {
    lead: {
      success: '¡Recibido! Guardamos tu nombre y tu correo solo para avisarte de novedades de esta parodia. Ningún perro fue consultado.',
      duplicate: 'Este correo ya está en la lista. Nuestros rescatistas ya lo olfatearon; no hace falta repetir.',
      failure: GENERIC
    },
    signup: {
      success: 'Cuenta creada. Revisa tu correo para confirmar tu dirección; si no lo ves, mira en spam (ningún perro lo tocó).',
      duplicate: 'No pudimos crear tu cuenta. Revisa los datos e inténtalo de nuevo.',
      failure: 'No pudimos crear tu cuenta. Revisa los datos e inténtalo de nuevo.'
    }
  };
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function q(form, sel) { return form.querySelector(sel); }

  function showFieldError(form, field, message) {
    var input = form.elements[field];
    var err = q(form, '[data-error-for="' + field + '"]');
    if (!input || !err) return false;
    input.setAttribute('aria-invalid', 'true');
    err.textContent = message;
    err.hidden = false;
    return true;
  }

  function clearField(form, field) {
    var input = form.elements[field];
    var err = q(form, '[data-error-for="' + field + '"]');
    if (input) input.removeAttribute('aria-invalid');
    if (err) { err.textContent = ''; err.hidden = true; }
  }

  function setFormError(form, message) {
    var el = q(form, '[data-form-error]');
    if (!el) return;
    el.textContent = message || '';
    el.hidden = !message;
  }

  function setStatus(form, message) {
    var el = q(form, '[data-form-status]');
    if (!el) return;
    el.textContent = message || '';
    el.hidden = !message;
  }

  function clearAll(form) {
    ['name', 'email', 'password', 'consent'].forEach(function (f) { clearField(form, f); });
    setFormError(form, '');
    setStatus(form, '');
  }

  function validate(form, kind) {
    var errors = {};
    var f = form.elements;
    if (kind === 'lead' && !f.name.value.trim()) errors.name = FIELD_MSG.name;
    var email = f.email.value.trim();
    if (!email || email.length > 254 || !EMAIL_RE.test(email)) errors.email = FIELD_MSG.email;
    if (kind === 'signup') {
      var len = f.password.value.length;
      if (len < 8) errors.password = FIELD_MSG.password;
      else if (len > 72) errors.password = 'La contraseña no puede superar los 72 caracteres.';
    }
    if (!f.consent.checked) errors.consent = FIELD_MSG.consent;
    return errors;
  }

  var ORDER = ['name', 'email', 'password', 'consent'];

  function showErrors(form, errors) {
    var first = null;
    ORDER.forEach(function (field) {
      if (errors[field] && showFieldError(form, field, errors[field]) && !first) first = form.elements[field];
    });
    if (first) first.focus();
    return !!first;
  }

  function setLoading(form, loading) {
    var btn = q(form, 'button[type="submit"]');
    if (!btn) return;
    if (!btn.dataset.label) btn.dataset.label = btn.textContent;
    btn.disabled = loading;
    btn.textContent = loading ? btn.dataset.loadingText : btn.dataset.label;
    form.setAttribute('aria-busy', String(loading));
  }

  function buildPayload(form, kind) {
    var f = form.elements;
    if (kind === 'lead') {
      return {
        name: f.name.value.trim(),
        email: f.email.value.trim(),
        consent: true,
        website: f.website ? f.website.value : '',
        source: 'landing'
      };
    }
    var payload = { email: f.email.value.trim(), password: f.password.value, consent: true };
    var name = f.name.value.trim();
    if (name) payload.name = name;
    return payload;
  }

  function readJson(res) {
    return res.json().catch(function () { return null; });
  }

  function handleResponse(form, kind, res, data) {
    var copy = COPY[kind];
    if (res.ok) {
      form.reset();
      setStatus(form, copy.success);
      return;
    }
    if (res.status === 409) {
      if (kind === 'lead' && showFieldError(form, 'email', copy.duplicate)) form.elements.email.focus();
      else setFormError(form, copy.duplicate);
      return;
    }
    if (res.status === 429) { setFormError(form, TOO_MANY); return; }
    if (res.status === 503) { setFormError(form, UNAVAILABLE); return; }
    if (res.status === 422) {
      var shown = false;
      var errs = data && Array.isArray(data.errors) ? data.errors : [];
      var byField = {};
      errs.forEach(function (e) {
        if (e && e.field && !byField[e.field]) byField[e.field] = FIELD_MSG[e.field] || e.message || FIELD_MSG.email;
      });
      shown = showErrors(form, byField);
      if (!shown) setFormError(form, copy.failure);
      return;
    }
    setFormError(form, copy.failure);
  }

  function initForm(form) {
    var kind = form.dataset.kind;
    var endpoint = form.dataset.endpoint;
    if (!kind || !endpoint || !COPY[kind]) return;

    form.addEventListener('input', function (e) {
      if (e.target && e.target.name) clearField(form, e.target.name);
      setFormError(form, '');
    });
    form.addEventListener('change', function (e) {
      if (e.target && e.target.name) clearField(form, e.target.name);
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (form.getAttribute('aria-busy') === 'true') return;
      clearAll(form);

      var errors = validate(form, kind);
      if (showErrors(form, errors)) return;

      setLoading(form, true);
      var ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
      var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, 15000) : null;

      fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(buildPayload(form, kind)),
        signal: ctrl ? ctrl.signal : undefined
      })
        .then(function (res) {
          return readJson(res).then(function (data) { handleResponse(form, kind, res, data); });
        })
        .catch(function () {
          setFormError(form, COPY[kind].failure);
        })
        .then(function () {
          if (timer) clearTimeout(timer);
          setLoading(form, false);
        });
    });
  }

  document.querySelectorAll('form[data-kind]').forEach(initForm);
})();
