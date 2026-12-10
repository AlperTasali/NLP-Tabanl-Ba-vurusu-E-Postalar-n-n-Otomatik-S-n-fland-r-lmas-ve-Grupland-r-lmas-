import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  TextInput,
  Switch,
  TouchableOpacity,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  Alert,
  StyleSheet,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import colors from '../constants/colors';
import {
  getImapSettings,
  testImapConnection,
  saveImapSettings,
} from '../services/imapService';

const PROVIDERS = [
  { key: 'gmail', label: 'Gmail', host: 'imap.gmail.com', port: '993', use_ssl: true },
  { key: 'outlook', label: 'Outlook', host: 'outlook.office365.com', port: '993', use_ssl: true },
  { key: 'yahoo', label: 'Yahoo', host: 'imap.mail.yahoo.com', port: '993', use_ssl: true },
  { key: 'custom', label: 'Özel', host: '', port: '993', use_ssl: true },
];

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function ImapSettingsScreen() {
  const [provider, setProvider] = useState('gmail');
  const [form, setForm] = useState({
    host: 'imap.gmail.com',
    port: '993',
    username: '',
    password: '',
    use_ssl: true,
    folder: 'INBOX',
  });

  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState({});
  const [initialLoading, setInitialLoading] = useState(true);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [statusBanner, setStatusBanner] = useState(null); // { type: 'success' | 'error', text: string }

  useEffect(() => {
    let active = true;
    getImapSettings()
      .then((data) => {
        if (!active || !data) return;
        const matched = PROVIDERS.find((p) => p.host && p.host === data.host);
        setProvider(matched ? matched.key : 'custom');
        setForm({
          host: data.host || '',
          port: data.port ? String(data.port) : '993',
          username: data.username || '',
          password: data.password || '',
          use_ssl: typeof data.use_ssl === 'boolean' ? data.use_ssl : true,
          folder: data.folder || 'INBOX',
        });
      })
      .catch(() => {})
      .finally(() => {
        if (active) setInitialLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    if (errors[key]) {
      setErrors((prev) => ({ ...prev, [key]: null }));
    }
    if (statusBanner) setStatusBanner(null);
  };

  const handleSelectProvider = (selected) => {
    setProvider(selected.key);
    setStatusBanner(null);
    if (selected.key !== 'custom') {
      setForm((prev) => ({
        ...prev,
        host: selected.host,
        port: selected.port,
        use_ssl: selected.use_ssl,
      }));
      setErrors((prev) => ({ ...prev, host: null, port: null }));
    }
  };

  const validate = () => {
    const nextErrors = {};
    const trimmedHost = form.host.trim();
    const trimmedUser = form.username.trim();
    const portNum = Number(form.port);

    if (!trimmedHost) {
      nextErrors.host = 'IMAP sunucu adresi zorunludur.';
    }

    if (!form.port.trim() || !Number.isInteger(portNum) || portNum < 1 || portNum > 65535) {
      nextErrors.port = 'Geçerli bir port girin (1 - 65535).';
    }

    if (!trimmedUser) {
      nextErrors.username = 'E-posta / kullanıcı adı zorunludur.';
    } else if (!EMAIL_REGEX.test(trimmedUser)) {
      nextErrors.username = 'Geçerli bir e-posta adresi girin.';
    }

    if (!form.password) {
      nextErrors.password = 'Şifre veya uygulama şifresi zorunludur.';
    }

    if (!form.folder.trim()) {
      nextErrors.folder = 'Hedef klasör boş bırakılamaz.';
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleTestConnection = async () => {
    if (!validate()) return;
    setTesting(true);
    setStatusBanner(null);

    try {
      const result = await testImapConnection(form);
      setStatusBanner({ type: 'success', text: result.message });
    } catch (err) {
      setStatusBanner({
        type: 'error',
        text: err.message || 'Sunucuya bağlanılamadı.',
      });
    } finally {
      setTesting(false);
    }
  };

  const handleSave = async () => {
    if (!validate()) return;
    setSaving(true);
    setStatusBanner(null);

    try {
      await saveImapSettings(form);
      setStatusBanner({ type: 'success', text: 'IMAP ayarları başarıyla kaydedildi.' });
      Alert.alert('Başarılı', 'IMAP bağlantı ayarları kaydedildi.');
    } catch (err) {
      setStatusBanner({
        type: 'error',
        text: err.message || 'Ayarlar kaydedilirken hata oluştu.',
      });
    } finally {
      setSaving(false);
    }
  };

  const isBusy = testing || saving;

  if (initialLoading) {
    return (
      <SafeAreaView style={styles.safe}>
        <ActivityIndicator size="large" color={colors.primary} style={styles.loader} />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ScrollView
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <Text style={styles.title}>IMAP Bağlantı Ayarları</Text>
          <Text style={styles.subtitle}>
            Başvuru e-postalarının otomatik çekileceği posta kutusu bilgilerini girin.
          </Text>

          {statusBanner && (
            <View
              style={[
                styles.banner,
                statusBanner.type === 'success' ? styles.bannerSuccess : styles.bannerError,
              ]}
            >
              <Text
                style={[
                  styles.bannerText,
                  statusBanner.type === 'success'
                    ? styles.bannerSuccessText
                    : styles.bannerErrorText,
                ]}
              >
                {statusBanner.text}
              </Text>
            </View>
          )}

          <Text style={styles.sectionLabel}>Hızlı Sağlayıcı Seçimi</Text>
          <View style={styles.chipRow}>
            {PROVIDERS.map((p) => {
              const active = provider === p.key;
              return (
                <TouchableOpacity
                  key={p.key}
                  style={[styles.chip, active && styles.chipActive]}
                  onPress={() => handleSelectProvider(p)}
                  disabled={isBusy}
                >
                  <Text style={[styles.chipText, active && styles.chipTextActive]}>
                    {p.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>

          <View style={styles.card}>
            <View style={styles.field}>
              <Text style={styles.label}>IMAP Ana Bilgisayarı (Host)</Text>
              <TextInput
                style={[styles.input, errors.host && styles.inputError]}
                value={form.host}
                onChangeText={(v) => {
                  updateField('host', v);
                  setProvider('custom');
                }}
                placeholder="örn. imap.gmail.com"
                placeholderTextColor={colors.textMuted}
                autoCapitalize="none"
                autoCorrect={false}
                editable={!isBusy}
              />
              {errors.host && <Text style={styles.errorText}>{errors.host}</Text>}
            </View>

            <View style={styles.row}>
              <View style={[styles.field, styles.portField]}>
                <Text style={styles.label}>Bağlantı Noktası (Port)</Text>
                <TextInput
                  style={[styles.input, errors.port && styles.inputError]}
                  value={form.port}
                  onChangeText={(v) => updateField('port', v.replace(/[^0-9]/g, ''))}
                  placeholder="993"
                  placeholderTextColor={colors.textMuted}
                  keyboardType="numeric"
                  maxLength={5}
                  editable={!isBusy}
                />
                {errors.port && <Text style={styles.errorText}>{errors.port}</Text>}
              </View>

              <View style={[styles.field, styles.folderField]}>
                <Text style={styles.label}>Hedef Klasör</Text>
                <TextInput
                  style={[styles.input, errors.folder && styles.inputError]}
                  value={form.folder}
                  onChangeText={(v) => updateField('folder', v)}
                  placeholder="INBOX"
                  placeholderTextColor={colors.textMuted}
                  autoCapitalize="none"
                  autoCorrect={false}
                  editable={!isBusy}
                />
                {errors.folder && <Text style={styles.errorText}>{errors.folder}</Text>}
              </View>
            </View>

            <View style={styles.field}>
              <Text style={styles.label}>Kullanıcı Adı / E-posta</Text>
              <TextInput
                style={[styles.input, errors.username && styles.inputError]}
                value={form.username}
                onChangeText={(v) => updateField('username', v)}
                placeholder="ik@sirketiniz.com"
                placeholderTextColor={colors.textMuted}
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                editable={!isBusy}
              />
              {errors.username && <Text style={styles.errorText}>{errors.username}</Text>}
            </View>

            <View style={styles.field}>
              <Text style={styles.label}>Şifre / Uygulama Şifresi</Text>
              <View style={[styles.passwordRow, errors.password && styles.inputError]}>
                <TextInput
                  style={styles.passwordInput}
                  value={form.password}
                  onChangeText={(v) => updateField('password', v)}
                  placeholder="Uygulama şifrenizi girin"
                  placeholderTextColor={colors.textMuted}
                  secureTextEntry={!showPassword}
                  autoCapitalize="none"
                  autoCorrect={false}
                  editable={!isBusy}
                />
                <TouchableOpacity
                  style={styles.toggleBtn}
                  onPress={() => setShowPassword((prev) => !prev)}
                >
                  <Text style={styles.toggleBtnText}>
                    {showPassword ? 'Gizle' : 'Göster'}
                  </Text>
                </TouchableOpacity>
              </View>
              {errors.password && <Text style={styles.errorText}>{errors.password}</Text>}
            </View>

            <View style={styles.switchRow}>
              <View style={styles.flex}>
                <Text style={styles.label}>SSL / TLS Kullan</Text>
                <Text style={styles.hint}>Güvenli bağlantı için açık kalması önerilir</Text>
              </View>
              <Switch
                value={form.use_ssl}
                onValueChange={(v) => updateField('use_ssl', v)}
                trackColor={{ false: colors.border, true: colors.primary }}
                thumbColor={colors.white}
                disabled={isBusy}
              />
            </View>
          </View>

          <View style={styles.actions}>
            <TouchableOpacity
              style={[styles.secondaryBtn, isBusy && styles.btnDisabled]}
              onPress={handleTestConnection}
              disabled={isBusy}
              activeOpacity={0.8}
            >
              {testing ? (
                <ActivityIndicator size="small" color={colors.primary} />
              ) : (
                <Text style={styles.secondaryBtnText}>Bağlantıyı Test Et</Text>
              )}
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.primaryBtn, isBusy && styles.btnDisabled]}
              onPress={handleSave}
              disabled={isBusy}
              activeOpacity={0.8}
            >
              {saving ? (
                <ActivityIndicator size="small" color={colors.white} />
              ) : (
                <Text style={styles.primaryBtnText}>Ayarları Kaydet</Text>
              )}
            </TouchableOpacity>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  flex: { flex: 1 },
  loader: { marginTop: 60 },
  content: { padding: 16, paddingBottom: 32 },
  title: { fontSize: 24, fontWeight: '700', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textMuted, marginTop: 4, marginBottom: 16 },
  banner: {
    padding: 12,
    borderRadius: 12,
    marginBottom: 16,
    borderWidth: 1,
  },
  bannerSuccess: { backgroundColor: '#DCFCE7', borderColor: '#86EFAC' },
  bannerError: { backgroundColor: '#FEE2E2', borderColor: '#FCA5A5' },
  bannerText: { fontSize: 13, fontWeight: '600' },
  bannerSuccessText: { color: '#166534' },
  bannerErrorText: { color: '#991B1B' },
  sectionLabel: { fontSize: 13, fontWeight: '600', color: colors.textMuted, marginBottom: 8 },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 16 },
  chip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 999,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipText: { fontSize: 13, fontWeight: '600', color: colors.textMuted },
  chipTextActive: { color: colors.white },
  card: {
    backgroundColor: colors.surface,
    borderRadius: 16,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.border,
  },
  row: { flexDirection: 'row', gap: 10 },
  portField: { flex: 1 },
  folderField: { flex: 1.4 },
  field: { marginBottom: 14 },
  label: { fontSize: 13, fontWeight: '600', color: colors.text, marginBottom: 6 },
  hint: { fontSize: 12, color: colors.textMuted },
  input: {
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: colors.text,
  },
  inputError: { borderColor: colors.error },
  errorText: { fontSize: 12, color: colors.error, marginTop: 4 },
  passwordRow: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 10,
  },
  passwordInput: {
    flex: 1,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: colors.text,
  },
  toggleBtn: { paddingHorizontal: 12, paddingVertical: 10 },
  toggleBtnText: { fontSize: 13, fontWeight: '600', color: colors.primary },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingTop: 6,
  },
  actions: { marginTop: 18, gap: 10 },
  secondaryBtn: {
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderWidth: 1.5,
    borderColor: colors.primary,
  },
  secondaryBtnText: { fontSize: 15, fontWeight: '700', color: colors.primary },
  primaryBtn: {
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    backgroundColor: colors.primary,
  },
  primaryBtnText: { fontSize: 15, fontWeight: '700', color: colors.white },
  btnDisabled: { opacity: 0.6 },
});