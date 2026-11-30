import { StatusBar } from 'expo-status-bar';
import { StyleSheet, Text, View } from 'react-native';

import FileUpload from './Screens/UploadFile.jsx'
import BusinessChat from './Screens/BusinessChat.jsx'

export default function App() {
  return (
    <View style={styles.container}>
      <BusinessChat/>


   
      <StatusBar style="auto" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
  },
});
