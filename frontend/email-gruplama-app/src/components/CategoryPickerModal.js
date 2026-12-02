import React from 'react';
import {
  Modal,
  View,
  Text,
  TouchableOpacity,
  Pressable,
  StyleSheet,
} from 'react-native';
import colors from '../constants/colors';
import { COLUMN_ORDER } from '../utils/classify';
import { getCategoryStyle } from './ApplicationCard';

export default function CategoryPickerModal({
  visible,
  application,
  onSelect,
  onClose,
}) {
  if (!application) return null;

  return (
    <Modal
      visible={visible}
      transparent
      animationType="fade"
      onRequestClose={onClose}
    >
      <Pressable style={styles.overlay} onPress={onClose}>
        <Pressable style={styles.sheet} onPress={() => {}}>
          <Text style={styles.title}>Kategori Değiştir</Text>
          <Text style={styles.subtitle} numberOfLines={1}>
            {application.aday_adi}
          </Text>

          <View style={styles.options}>
            {COLUMN_ORDER.map((category) => {
              const active = application.category === category;
              const catStyle = getCategoryStyle(category);

              return (
                <TouchableOpacity
                  key={category}
                  style={[styles.option, active && styles.optionActive]}
                  onPress={() => onSelect(category)}
                  activeOpacity={0.75}
                >
                  <View style={[styles.dot, { backgroundColor: catStyle.fg }]} />
                  <Text
                    style={[styles.optionText, active && styles.optionTextActive]}
                  >
                    {category}
                  </Text>
                  {active && <Text style={styles.check}>✓</Text>}
                </TouchableOpacity>
              );
            })}
          </View>

          <TouchableOpacity style={styles.cancelBtn} onPress={onClose}>
            <Text style={styles.cancelText}>Vazgeç</Text>
          </TouchableOpacity>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.45)',
    justifyContent: 'center',
    padding: 20,
  },
  sheet: {
    backgroundColor: colors.surface,
    borderRadius: 18,
    padding: 18,
  },
  title: { fontSize: 18, fontWeight: '700', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textMuted, marginTop: 2, marginBottom: 14 },
  options: { gap: 8 },
  option: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.background,
  },
  optionActive: {
    borderColor: colors.primary,
    backgroundColor: colors.surface,
  },
  dot: { width: 10, height: 10, borderRadius: 5, marginRight: 10 },
  optionText: { flex: 1, fontSize: 14, fontWeight: '500', color: colors.text },
  optionTextActive: { fontWeight: '700', color: colors.primary },
  check: { fontSize: 16, fontWeight: '700', color: colors.primary },
  cancelBtn: {
    marginTop: 14,
    paddingVertical: 11,
    borderRadius: 10,
    alignItems: 'center',
    backgroundColor: colors.border,
  },
  cancelText: { fontSize: 14, fontWeight: '600', color: colors.text },
});