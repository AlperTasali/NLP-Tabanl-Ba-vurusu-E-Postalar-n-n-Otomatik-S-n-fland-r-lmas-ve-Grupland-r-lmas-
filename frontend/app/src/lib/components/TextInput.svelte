<script>
  import { onDestroy, tick } from 'svelte';

  import { passwordFocused, passwordShown, syncPasswordFocus } from '../passwordFocus.js';
  import EyeGlyph from './EyeGlyph.svelte';

  let {
    label,
    value = $bindable(''),
    type = 'text',
    placeholder = '',
    error = '',
    autocomplete = 'off',
    rows = undefined,
    required = false,
    disabled = false,
  } = $props();

  const uid = Math.random().toString(36).slice(2, 9);
  const inputId = `field-${uid}`;
  let showPassword = $state(false);
  const effectiveType = $derived(
    type === 'password' && showPassword ? 'text' : type,
  );
  const isPassword = $derived(type === 'password');

  function handleFocus() {
    if (!isPassword) return;
    passwordFocused.set(true);
    passwordShown.set(showPassword);
  }

  function handleBlur() {
    if (!isPassword) return;
    setTimeout(syncPasswordFocus, 0);
  }

  function togglePassword() {
    showPassword = !showPassword;
    if (isPassword) tick().then(syncPasswordFocus);
  }

  onDestroy(() => {
    if (isPassword) setTimeout(syncPasswordFocus, 0);
  });
</script>

<div class="field">
  {#if label}
    <label class="mono-label" for={inputId}>{label}</label>
  {/if}
  <div class="input-row" class:has-error={!!error}>
    {#if rows}
      <textarea
        id={inputId}
        bind:value
        {placeholder}
        {rows}
        {required}
        {disabled}
        autocomplete={autocomplete}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={error ? `${inputId}-error` : undefined}
      ></textarea>
    {:else}
      <input
        id={inputId}
        bind:value
        type={effectiveType}
        {placeholder}
        {required}
        {disabled}
        autocomplete={autocomplete}
        data-password-field={isPassword ? 'true' : undefined}
        data-password-visible={isPassword ? String(showPassword) : undefined}
        onfocus={handleFocus}
        onblur={handleBlur}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={error ? `${inputId}-error` : undefined}
      />
    {/if}
    {#if type === 'password' && !disabled}
      <button
        type="button"
        class="toggle"
        aria-label={showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'}
        aria-pressed={showPassword}
        title={showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'}
        onmousedown={(e) => e.preventDefault()}
        onclick={togglePassword}
      >
        <EyeGlyph size={19} state={showPassword ? 'open' : 'closed'} />
      </button>
    {/if}
  </div>
  {#if error}
    <p class="error-text" id={`${inputId}-error`} role="alert">{error}</p>
  {/if}
</div>

<style>
  .field {
    display: flex;
    flex-direction: column;
    gap: 5px;
    margin-bottom: var(--space-3);
    min-width: 0;
  }

  .input-row {
    display: flex;
    align-items: stretch;
    background: var(--card);
    border: 1px solid var(--ink);
    border-radius: 0;
  }

  .input-row:focus-within {
    outline: 2px solid var(--signal);
    outline-offset: 1px;
  }

  .input-row.has-error {
    border-color: var(--error-text);
  }

  input,
  textarea {
    flex: 1;
    min-width: 0;
    border: 0;
    background: transparent;
    color: var(--ink);
    font-size: 16px;
    padding: 10px 12px;
    min-height: 44px;
  }

  input::placeholder,
  textarea::placeholder {
    color: var(--muted);
    opacity: 0.85;
  }

  input:disabled,
  textarea:disabled {
    color: var(--muted);
    cursor: not-allowed;
  }

  textarea {
    resize: vertical;
    line-height: 1.5;
  }

  input:focus,
  textarea:focus {
    outline: none;
  }

  .toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: 0;
    border-left: 1px solid var(--ink);
    border-radius: 0;
    background: transparent;
    color: var(--ink);
    padding: 0;
    min-height: 44px;
    min-width: 44px;
    width: 44px;
    transition: background-color 0.14s ease;
  }

  .toggle:hover {
    background: var(--paper);
  }

  .toggle:focus-visible {
    outline: 2px solid var(--signal);
    outline-offset: -3px;
  }

  .error-text {
    margin: 0;
    color: var(--error-text);
    font-size: 13px;
    font-weight: 600;
  }
</style>
