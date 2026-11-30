

import React, { useState } from 'react';
import { View, Text, Button } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import axios from 'axios';

export default function FileUpload() {

    const [file, setFile] = useState(null);

    const pickFile = async () => {

        try {
            const result = await DocumentPicker.getDocumentAsync({
                type: ['application/pdf', 'text/csv'],
                copyToCacheDirectory: true,
            });

            if (!result.canceled) {
                setFile(result.assets[0]);
                console.log("Selected file:", result.assets[0].name);
            }

        } catch (error) {
            console.error("File selection error:", error);
        }
    };

    const uploadFile = async () => {

        if (!file) {
            console.log("No file selected");
            return;
        }

        const formData = new FormData();

        formData.append('file', {
            uri: file.uri,
            name: file.name,
            type: file.mimeType || 'application/octet-stream',
        });

        try {
            const response = await axios.post(
                'http://YOUR_MAC_IP:8000/upload',
                formData
            );

            console.log("Backend response:", response.data);

        } catch (error) {
            console.error(
                "Upload error:",
                error.response?.data || error.message
            );
        }
    };

    return (
        <View style={{ padding: 20 }}>

            <Button
                title="Select File"
                onPress={pickFile}
            />

            {file && (
                <Text>Selected: {file.name}</Text>
            )}

            <Button
                title="Upload File"
                onPress={uploadFile}
            />

        </View>
    );
}
