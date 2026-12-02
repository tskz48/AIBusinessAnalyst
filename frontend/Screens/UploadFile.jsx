import React, { useState } from 'react';
import {
    View,
    Text,
    TouchableOpacity,
    StyleSheet,
    ActivityIndicator,
    Platform,
} from 'react-native';

import { Ionicons } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import axios from 'axios';

export default function FileUpload({ onUploadSuccess }) {

    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState(false);

    const pickFile = async () => {
        try {
            const result = await DocumentPicker.getDocumentAsync({
                type: [
                    'text/csv',
                    'application/vnd.ms-excel',
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                ],
                copyToCacheDirectory: true,
            });

            if (!result.canceled) {
                setFile(result.assets[0]);
                setError('');
                setSuccess(false);
            }

        } catch (error) {
            setError('Unable to select file.');
        }
    };

    const uploadFile = async () => {

        if (!file || uploading) return;

        setUploading(true);
        setError('');
        setSuccess(false);

        const formData = new FormData();

        try {
            if (Platform.OS === 'web') {
                formData.append('file', file.file);
            } else {
                formData.append('file', {
                    uri: file.uri,
                    name: file.name,
                    type: file.mimeType || 'application/octet-stream',
                });
            }

            const response = await axios.post(
                'http://192.168.1.133:8000/upload',
                formData
            );

            setSuccess(true);
            onUploadSuccess(response.data);

        } catch (error) {
            setError('Upload failed. Please try again.');

            console.error(
                error.response?.data || error.message
            );

        } finally {
            setUploading(false);
        }
    };

    return (
        <View style={styles.container}>

            {/* Application header */}

            <View style={styles.header}>
                <View style={styles.logo}>
                    <Ionicons
                        name="analytics-outline"
                        size={25}
                        color="#FFFFFF"
                    />
                </View>

                <View>
                    <Text style={styles.appTitle}>
                        AI Business Analyst
                    </Text>

                    <Text style={styles.appSubtitle}>
                        Data analytics workspace
                    </Text>
                </View>
            </View>

            {/* Main content */}

            <View style={styles.content}>

                <Text style={styles.title}>
                    Upload your dataset
                </Text>

                <Text style={styles.subtitle}>
                    Import your business data to uncover
                    actionable insights.
                </Text>

                <View style={styles.card}>

                    {/* File selection area */}

                    <View style={styles.uploadArea}>

                        <View style={styles.iconContainer}>
                            <Ionicons
                                name="cloud-upload-outline"
                                size={36}
                                color="#1E3A5F"
                            />
                        </View>

                        <Text style={styles.uploadTitle}>
                            Select your dataset
                        </Text>

                        <Text style={styles.fileFormats}>
                            CSV, XLS and XLSX files supported
                        </Text>

                        <TouchableOpacity
                            style={styles.browseButton}
                            onPress={pickFile}
                            disabled={uploading}
                        >
                            <Text style={styles.browseText}>
                                Browse files
                            </Text>
                        </TouchableOpacity>

                    </View>

                    {/* Selected file */}

                    {file && (
                        <View style={styles.selectedFile}>

                            <View style={styles.fileIcon}>
                                <Ionicons
                                    name="document-text-outline"
                                    size={24}
                                    color="#15803D"
                                />
                            </View>

                            <View style={styles.fileDetails}>
                                <Text
                                    style={styles.fileName}
                                    numberOfLines={1}
                                >
                                    {file.name}
                                </Text>

                                <Text style={styles.fileStatus}>
                                    {success
                                        ? 'Uploaded successfully'
                                        : 'Ready to upload'}
                                </Text>
                            </View>

                            <TouchableOpacity
                                disabled={uploading}
                                onPress={() => {
                                    setFile(null);
                                    setSuccess(false);
                                    setError('');
                                }}
                            >
                                <Ionicons
                                    name="close-outline"
                                    size={23}
                                    color="#64748B"
                                />
                            </TouchableOpacity>

                        </View>
                    )}

                    {/* Upload button */}

                    <TouchableOpacity
                        style={[
                            styles.uploadButton,
                            (!file || uploading || success)
                                && styles.disabledButton
                        ]}
                        onPress={uploadFile}
                        disabled={!file || uploading || success}
                    >
                        {uploading ? (
                            <ActivityIndicator color="#FFFFFF" />
                        ) : (
                            <Ionicons
                                name={success
                                    ? "checkmark-circle-outline"
                                    : "arrow-up-circle-outline"}
                                size={22}
                                color="#FFFFFF"
                            />
                        )}

                        <Text style={styles.uploadButtonText}>
                            {uploading
                                ? 'Uploading...'
                                : success
                                    ? 'Upload complete'
                                    : 'Upload dataset'}
                        </Text>

                    </TouchableOpacity>

                    {error !== '' && (
                        <Text style={styles.errorText}>
                            {error}
                        </Text>
                    )}

                    {success && (
                        <Text style={styles.successText}>
                            Your dataset is ready for analysis.
                        </Text>
                    )}

                </View>

                <Text style={styles.footer}>
                    Upload a dataset to start your conversational analysis.
                </Text>

            </View>

        </View>
    );
}