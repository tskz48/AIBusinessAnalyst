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
import { SafeAreaView } from 'react-native-safe-area-context';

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
            
                formData.append('file', {
                    uri: file.uri,
                    name: file.name,
                    type: file.mimeType || 'application/octet-stream',
                });
            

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
        <SafeAreaView style={styles.container}>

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

        </SafeAreaView>
    );
}

const styles = StyleSheet.create({

    container: {
        flex: 1,
        backgroundColor: '#F1F5F9',
        padding: 24,
    },

    header: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 12,
        paddingBottom: 20,
        borderBottomWidth: 1,
        borderBottomColor: '#E2E8F0',
    },

    logo: {
        width: 44,
        height: 44,
        borderRadius: 12,
        backgroundColor: '#1E3A5F',
        justifyContent: 'center',
        alignItems: 'center',
    },

    appTitle: {
        fontSize: 20,
        fontWeight: '700',
        color: '#0F172A',
    },

    appSubtitle: {
        fontSize: 13,
        color: '#64748B',
        marginTop: 3,
    },

    content: {
        width: '100%',
        maxWidth: 560,
        alignSelf: 'center',
        marginTop: 40,
    },

    title: {
        fontSize: 28,
        fontWeight: '700',
        color: '#0F172A',
        textAlign: 'center',
    },

    subtitle: {
        fontSize: 14,
        color: '#64748B',
        textAlign: 'center',
        lineHeight: 22,
        marginTop: 10,
        marginBottom: 28,
    },

    card: {
        backgroundColor: '#FFFFFF',
        borderRadius: 18,
        padding: 24,
        borderWidth: 1,
        borderColor: '#E2E8F0',

        shadowColor: '#0F172A',
        shadowOffset: {
            width: 0,
            height: 4,
        },
        shadowOpacity: 0.06,
        shadowRadius: 12,
        elevation: 3,
    },

    uploadArea: {
        backgroundColor: '#F8FAFC',
        borderWidth: 1.5,
        borderColor: '#CBD5E1',
        borderStyle: 'dashed',
        borderRadius: 12,
        padding: 24,
        alignItems: 'center',
    },

    iconContainer: {
        width: 70,
        height: 70,
        backgroundColor: '#E8EFFA',
        borderRadius: 18,
        justifyContent: 'center',
        alignItems: 'center',
        marginBottom: 18,
    },

    uploadTitle: {
        fontSize: 17,
        fontWeight: '600',
        color: '#1E293B',
    },

    fileFormats: {
        fontSize: 13,
        color: '#64748B',
        marginTop: 8,
        textAlign: 'center',
    },

    browseButton: {
        backgroundColor: '#FFFFFF',
        borderWidth: 1,
        borderColor: '#CBD5E1',
        borderRadius: 8,
        paddingVertical: 12,
        paddingHorizontal: 24,
        marginTop: 20,
    },

    browseText: {
        color: '#1E3A5F',
        fontWeight: '600',
        fontSize: 14,
    },

    selectedFile: {
        flexDirection: 'row',
        alignItems: 'center',
        backgroundColor: '#F8FAFC',
        borderRadius: 10,
        padding: 12,
        marginTop: 20,
        gap: 12,
    },

    fileIcon: {
        backgroundColor: '#DCFCE7',
        width: 44,
        height: 44,
        borderRadius: 10,
        alignItems: 'center',
        justifyContent: 'center',
    },

    fileDetails: {
        flex: 1,
    },

    fileName: {
        fontSize: 14,
        fontWeight: '600',
        color: '#1E293B',
    },

    fileStatus: {
        fontSize: 12,
        color: '#64748B',
        marginTop: 4,
    },

    uploadButton: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#1E3A5F',
        borderRadius: 10,
        padding: 16,
        marginTop: 20,
        gap: 10,
    },

    uploadButtonText: {
        color: '#FFFFFF',
        fontSize: 15,
        fontWeight: '600',
    },

    disabledButton: {
        opacity: 0.5,
    },

    errorText: {
        color: '#DC2626',
        textAlign: 'center',
        marginTop: 15,
        fontSize: 13,
    },

    successText: {
        color: '#15803D',
        textAlign: 'center',
        marginTop: 15,
        fontSize: 13,
    },

    footer: {
        fontSize: 12,
        color: '#64748B',
        textAlign: 'center',
        marginTop: 24,
        lineHeight: 18,
    },

});