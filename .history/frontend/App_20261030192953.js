import React, { useState } from 'react';
import { View } from 'react-native';
import { StatusBar } from 'expo-status-bar';

import FileUpload from './Screens/UploadFile.jsx';
import BusinessChat from './Screens/BusinessChat.jsx';


export default function App() {

    const [activeFile, setActiveFile] = useState(null);
    const [showUpload, setShowUpload] = useState(true);


    // Called after successful upload
    const handleUploadSuccess = (fileInfo) => {

        setActiveFile(fileInfo);

        // Switch to chat screen
        setShowUpload(false);

    };


    return (

        <View style={{ flex: 1, backgroundColor: '#F5F7FA' }}>

            {showUpload ? (

                <FileUpload
                    onUploadSuccess={handleUploadSuccess}
                />

            ) : (

                <BusinessChat
                    filename={activeFile?.filename}
                    onChangeDataset={() => setShowUpload(true)}
                />

            )}

            <StatusBar style="auto" />

        </View>

    );
}
