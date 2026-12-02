import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, ActivityIndicator, Alert, StyleSheet } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import colors from '../constants/colors';
import ViewToggle from '../components/ViewToggle';
import KanbanBoard from '../components/KanbanBoard';
import ListView from '../components/ListView';
import CategoryPickerModal from '../components/CategoryPickerModal';
import {
  getApplications,
  updateApplicationCategory,
} from '../services/applicationService';
import { normalizeApplications } from '../utils/classify';

export default function ApplicationsScreen() {
  const [raw, setRaw] = useState([]);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState('kanban');
  const [selectedApp, setSelectedApp] = useState(null);

  useEffect(() => {
    let active = true;
    getApplications()
      .then((data) => {
        if (active) {
          setRaw(data);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (active) {
          setLoading(false);
          Alert.alert('Hata', err.message || 'Başvurular yüklenemedi.');
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const applications = useMemo(() => normalizeApplications(raw), [raw]);

  const handleSelectCategory = async (newCategory) => {
    if (!selectedApp) return;

    const targetId = selectedApp.id;
    const previousRaw = raw;

    // Optimistic update: kart anında yeni kolona taşınır
    setRaw((prev) =>
      prev.map((item) =>
        item.id === targetId ? { ...item, manual_category: newCategory } : item
      )
    );
    setSelectedApp(null);

    try {
      await updateApplicationCategory(targetId, newCategory);
    } catch (err) {
      // API hata verirse eski haline döndür
      setRaw(previousRaw);
      Alert.alert(
        'Güncelleme Başarısız',
        err.message || 'Kategori değiştirilemedi, işlem geri alındı.'
      );
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <View style={styles.header}>
        <Text style={styles.title}>Başvurular</Text>
        <Text style={styles.subtitle}>{applications.length} başvuru</Text>
        <ViewToggle value={view} onChange={setView} />
      </View>

      {loading ? (
        <ActivityIndicator size="large" color={colors.primary} style={styles.loader} />
      ) : view === 'kanban' ? (
        <KanbanBoard
          applications={applications}
          onChangeCategory={setSelectedApp}
        />
      ) : (
        <ListView
          applications={applications}
          onChangeCategory={setSelectedApp}
        />
      )}

      <CategoryPickerModal
        visible={Boolean(selectedApp)}
        application={selectedApp}
        onSelect={handleSelectCategory}
        onClose={() => setSelectedApp(null)}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  header: { padding: 16 },
  title: { fontSize: 26, fontWeight: '700', color: colors.text },
  subtitle: { fontSize: 14, color: colors.textMuted, marginTop: 4, marginBottom: 16 },
  loader: { marginTop: 40 },
});