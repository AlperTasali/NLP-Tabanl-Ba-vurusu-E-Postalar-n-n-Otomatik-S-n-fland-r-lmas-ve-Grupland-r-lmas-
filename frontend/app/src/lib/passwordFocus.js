import { writable } from 'svelte/store';

// Şifre alanı odaktaysa logo gözü kapanır; kullanıcı şifreyi gösterdiyse açık kalır.
export const passwordFocused = writable(false);
export const passwordShown = writable(false);

export function syncPasswordFocus() {
  if (typeof document === 'undefined') return;
  const el = document.querySelector('[data-password-field]:focus');
  passwordFocused.set(!!el);
  passwordShown.set(!!el && el.dataset.passwordVisible === 'true');
}
