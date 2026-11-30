

import React, { useState } from 'react';
import { View, Text, Button } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import axios from 'axios';

export default function FileUpload({onUploadSuccess}) {

    const [file, setFile] = useState(null);

    const pickFile = async () => {

        try {
            const result = await DocumentPicker.getDocumentAsync({
                type: ['text/csv',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],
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
                'http://192.168.1.133:8000/upload',
                formData
            );

            console.log("Backend response:", response.data);

            onUploadSuccess(response.data);

        } catch (error) {
            console.error(
                "Upload error:",
                error.response?.data || error.message
            );
        }
    };

    return (
        <View style={{ padding: 150 }}>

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
