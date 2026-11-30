import React, { useState, useRef } from 'react';
import {KeyboardAvoidingView,  KeyboardStickyView} from 'react-native-keyboard-controller'


import {
    View,
    Text,
    TextInput,
    Pressable,
    ScrollView,
    ActivityIndicator,
    Platform,
    StyleSheet
} from 'react-native';

import axios from 'axios';


export default function BusinessChat({filename, onChangeDataset}) {

    const [question, setQuestion] = useState('');
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
  
    const scrollRef = useRef(null);


    // ---------------------------------
    // Send Question to FastAPI
    // ---------------------------------

    const sendQuestion = async () => {

        const userQuestion = question.trim();

        if (!userQuestion || loading) {
            return;
        }

        // Display the user's question
        setMessages(prev => [
            ...prev,
            {
                role: 'user',
                text: userQuestion
            }
        ]);

        setQuestion('');
        setLoading(true);

        try {

            const response = await axios.post(
                'http://192.168.1.133:8000/ask',
                {
                    question: userQuestion
                },
                {
                    timeout: 120000
                }
            );

            const data = response.data;

            console.log('Agent Response:', data);

            // Display the agent's response
            setMessages(prev => [
                ...prev,
                {
                    role: 'assistant',
                    text: data.answer || '',
                    table: data.table
                }
            ]);

        } catch (error) {

            console.error(
                'FastAPI Error:',
                error.response?.data || error.message
            );

            setMessages(prev => [
                ...prev,
                {
                    role: 'assistant',
                    text: 'Unable to retrieve the response. Please try again.'
                }
            ]);

        } finally {
            setLoading(false);
        }
    };


    // ---------------------------------
    // User Interface
    // ---------------------------------

    return (

         <View style={styles.container}>

            <Text style={styles.title}>
                AI Business Intelligence Analyst
            </Text>

            <Text style={styles.datasetName}>
    Current Dataset: {filename}
</Text>


            {/* Conversation History */}

              <KeyboardAvoidingView
            style={styles.keyboardArea}
            behavior="padding"
            automaticOffset={true}
        >

            <ScrollView
                ref={scrollRef}
                style={styles.chatContainer}
                contentContainerStyle={styles.chatContent}
                keyboardShouldPersistTaps="handled"
                onContentSizeChange={() =>
                    scrollRef.current?.scrollToEnd({
                        animated: true
                    })
                }
            >

               
                {messages.map((message, index) => (

                    <View
                        key={index}
                        style={[
                            styles.messageBubble,
                            message.role === 'user'
                                ? styles.userBubble
                                : styles.agentBubble
                        ]}
                    >

                        <Text style={styles.messageLabel}>
                            {message.role === 'user'
                                ? 'You'
                                : 'AI Business Analyst'}
                        </Text>

                        {Boolean(message.text) && (
                            <Text style={styles.messageText}>
                                {message.text}
                            </Text>
                        )}

                        {/* Display dataset tables */}

                        {Boolean(message.table) && (

                            <ScrollView
                                horizontal
                                style={styles.tableContainer}
                            >

                                <Text style={styles.tableText}>
                                    {message.table}
                                </Text>

                            </ScrollView>
                        )}

                    </View>

                ))}


                {/* Agent Loading Indicator */}

                {loading && (

                    <View style={styles.loadingContainer}>

                        <ActivityIndicator
                            size="small"
                            color="#2563EB"
                        />

                        <Text style={styles.loadingText}>
                            Analysing business data...
                        </Text>

                    </View>

                )}

            </ScrollView>

            <Pressable
    style={styles.changeDatasetButton}
    onPress={onChangeDataset}
>
    <Text style={styles.changeDatasetText}>
        Change Dataset
    </Text>
</Pressable>


            {/* User Question Input */}

            <View style={styles.inputContainer}>

                <Text style={styles.inputLabel}>
                    Enter your business question
                </Text>

                <TextInput
                    style={styles.input}
                    placeholder="Ask a question about your dataset..."
                    placeholderTextColor="#888"
                    value={question}
                    onChangeText={setQuestion}
                    multiline
                />

                <Pressable
                    style={[
                        styles.sendButton,
                        (loading || !question.trim()) &&
                            styles.disabledButton
                    ]}
                    onPress={sendQuestion}
                    disabled={loading || !question.trim()}
                >

                    <Text style={styles.sendButtonText}>
                        Send Question
                    </Text>

                </Pressable>

            </View>

         

        </KeyboardAvoidingView>

            </View>

    );
}


// ---------------------------------
// Styling
// ---------------------------------

const styles = StyleSheet.create({

    container: {
        flex: 1,
        backgroundColor: '#F5F7FA',
        padding: 15
    },

    title: {
        fontSize: 22,
        fontWeight: 'bold',
        textAlign: 'center',
        marginBottom: 20,
        color: '#1E293B',
        paddingTop: 100
    },

    chatContainer: {
        flex: 1,
        backgroundColor: '#FFFFFF',
        borderRadius: 12
    },

    chatContent: {
        padding: 15,
        flexGrow: 1
    },

    welcome: {
        textAlign: 'center',
        color: '#64748B',
        marginTop: 30
    },

    messageBubble: {
        padding: 12,
        borderRadius: 10,
        marginBottom: 15,
        maxWidth: '95%'
    },

    userBubble: {
        backgroundColor: '#DBEAFE',
        alignSelf: 'flex-end'
    },

    agentBubble: {
        backgroundColor: '#F1F5F9',
        alignSelf: 'flex-start'
    },

    messageLabel: {
        fontSize: 13,
        fontWeight: 'bold',
        marginBottom: 6,
        color: '#334155'
    },

    messageText: {
        fontSize: 15,
        lineHeight: 23,
        color: '#111827'
    },

    tableContainer: {
        marginTop: 10,
        maxWidth: '100%'
    },

    tableText: {
        fontFamily: Platform.select({
            ios: 'Menlo',
            android: 'monospace',
            default: 'monospace'
        }),
        fontSize: 12,
        color: '#111827'
    },

    loadingContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        marginVertical: 10
    },

    loadingText: {
        marginLeft: 10,
        color: '#64748B'
    },

    inputContainer: {
        paddingTop: 15,

        marginBottom: 40
    },

    inputLabel: {
        fontSize: 16,
        fontWeight: '600',
        marginBottom: 10,
        color: '#1E293B'
    },

    input: {
        borderWidth: 1,
        borderColor: '#CBD5E1',
        borderRadius: 8,
        padding: 12,
        backgroundColor: '#FFFFFF',
        minHeight: 55,
        maxHeight: 120,
        color: '#111827',
        textAlignVertical: 'top'
    },

    sendButton: {
        backgroundColor: '#2563EB',
        padding: 14,
        borderRadius: 8,
        alignItems: 'center',
        marginTop: 12
    },

    disabledButton: {
        backgroundColor: '#94A3B8'
    },

    sendButtonText: {
        color: '#FFFFFF',
        fontSize: 16,
        fontWeight: '600'
    },

    datasetName: {
    fontSize: 14,
    color: '#64748B',
    textAlign: 'center',
    marginBottom: 15
},

changeDatasetButton: {
    backgroundColor: '#64748B',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
    marginBottom: 15
},

changeDatasetText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600'
},

keyboardArea: {
    flex: 1
},


});