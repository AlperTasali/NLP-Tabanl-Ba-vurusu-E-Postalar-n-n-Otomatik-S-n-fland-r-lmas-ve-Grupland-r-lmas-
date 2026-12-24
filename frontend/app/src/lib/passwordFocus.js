import { writable } from 'svelte/store';

// Auth ekranlarındaki logonun gözü, herhangi bir şifre alanı odaktayken kapalı kalır.
export const passwordFocused = writable(false);

export function syncPasswordFocus() {
  if (typeof document === 'undefined') return;
  passwordFocused.set(!!document.querySelector('[data-password-field]:focus'));
}
