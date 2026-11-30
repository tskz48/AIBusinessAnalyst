import React, { useState, useEffect, useCallback } from 'react';

import {
    View,
    Text,
    Pressable,
    ScrollView,
    ActivityIndicator,
    Modal,
    StyleSheet
} from 'react-native';

import axios from 'axios';

const API_URL = 'http://192.168.1.133:8000';
const PAGE_SIZE = 20;


export default function DatasetViewer({ visible, onClose }) {

    const [rows, setRows] = useState([]);
    const [columns, setColumns] = useState([]);

    const [offset, setOffset] = useState(0);
    const [totalRows, setTotalRows] = useState(0);

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');


    // ----------------------------------
    // Retrieve Dataset from FastAPI
    // ----------------------------------

    const loadDataset = useCallback(async (pageOffset = 0) => {

        setLoading(true);
        setError('');

        try {

            const response = await axios.get(
                `${API_URL}/dataset`,
                {
                    params: {
                        offset: pageOffset,
                        limit: PAGE_SIZE
                    }
                }
            );

            const data = response.data;

            setRows(data.rows);
            setColumns(data.columns);

            setTotalRows(data.total_rows);
            setOffset(data.offset);

        } catch (error) {

            console.error('Dataset retrieval error:', error);

            setError('Unable to retrieve the dataset.');

        } finally {

            setLoading(false);

        }

    }, []);


    // Load the first page when the viewer opens
    useEffect(() => {

        if (visible) {
            loadDataset(0);
        }

    }, [visible, loadDataset]);


    // ----------------------------------
    // Pagination
    // ----------------------------------

    const nextPage = () => {

        if (offset + PAGE_SIZE < totalRows) {
            loadDataset(offset + PAGE_SIZE);
        }

    };


    const previousPage = () => {

        if (offset > 0) {
            loadDataset(Math.max(0, offset - PAGE_SIZE));
        }

    };


    // ----------------------------------
    // Dataset Viewer UI
    // ----------------------------------

    return (

        <Modal
            visible={visible}
            animationType="slide"
            onRequestClose={onClose}
        >

            <View style={styles.container}>

                <Text style={styles.title}>
                    Superstore Dataset
                </Text>

                <Pressable
                    style={styles.closeButton}
                    onPress={onClose}
                >
                    <Text style={styles.buttonText}>
                        Close
                    </Text>
                </Pressable>


                {loading && (
                    <ActivityIndicator
                        size="large"
                        color="#2563EB"
                    />
                )}

                {Boolean(error) && (
                    <Text style={styles.errorText}>
                        {error}
                    </Text>
                )}


                {/* Dataset Table */}

                <ScrollView
                    style={styles.tableContainer}
                    nestedScrollEnabled
                >

                    <ScrollView horizontal>

                        <View>

                            {/* Column Headers */}

                            <View style={styles.tableRow}>

                                {columns.map(column => (

                                    <Text
                                        key={column}
                                        style={styles.headerCell}
                                    >
                                        {column}
                                    </Text>

                                ))}

                            </View>


                            {/* Dataset Records */}

                            {rows.map((row, index) => (

                                <View
                                    key={`${offset}-${index}`}
                                    style={styles.tableRow}
                                >

                                    {columns.map(column => (

                                        <Text
                                            key={column}
                                            style={styles.cell}
                                        >
                                            {String(row[column] ?? '')}
                                        </Text>

                                    ))}

                                </View>

                            ))}

                        </View>

                    </ScrollView>

                </ScrollView>


                {/* Pagination Information */}

                <Text style={styles.pageText}>

                    {totalRows > 0
                        ? `Showing ${offset + 1}-${Math.min(
                            offset + rows.length,
                            totalRows
                        )} of ${totalRows} records`
                        : 'No records displayed'}

                </Text>


                {/* Pagination Buttons */}

                <View style={styles.paginationContainer}>

                    <Pressable
                        style={styles.pageButton}
                        onPress={previousPage}
                        disabled={offset === 0 || loading}
                    >
                        <Text style={styles.buttonText}>
                            Previous
                        </Text>
                    </Pressable>

                    <Pressable
                        style={styles.pageButton}
                        onPress={nextPage}
                        disabled={
                            offset + PAGE_SIZE >= totalRows ||
                            loading
                        }
                    >
                        <Text style={styles.buttonText}>
                            Next
                        </Text>
                    </Pressable>

                </View>

            </View>

        </Modal>

    );
}


// ----------------------------------
// Styling
// ----------------------------------

const styles = StyleSheet.create({

    container: {
        flex: 1,
        backgroundColor: '#F5F7FA',
        padding: 20,
        paddingTop: 55
    },

    title: {
        fontSize: 22,
        fontWeight: 'bold',
        textAlign: 'center',
        marginBottom: 20,
        color: '#1E293B'
    },

    closeButton: {
        backgroundColor: '#64748B',
        padding: 12,
        borderRadius: 8,
        alignItems: 'center',
        marginBottom: 20
    },

    tableContainer: {
        flex: 1
    },

    tableRow: {
        flexDirection: 'row'
    },

    headerCell: {
        width: 150,
        padding: 10,
        backgroundColor: '#DBEAFE',
        borderWidth: 1,
        borderColor: '#CBD5E1',
        fontWeight: 'bold',
        color: '#111827'
    },

    cell: {
        width: 150,
        padding: 10,
        borderWidth: 1,
        borderColor: '#CBD5E1',
        color: '#111827'
    },

    pageText: {
        textAlign: 'center',
        marginVertical: 15,
        color: '#334155'
    },

    paginationContainer: {
        flexDirection: 'row',
        justifyContent: 'space-between'
    },

    pageButton: {
        backgroundColor: '#2563EB',
        padding: 12,
        borderRadius: 8
    },

    buttonText: {
        color: '#FFFFFF',
        fontWeight: '600'
    },

    errorText: {
        color: '#DC2626',
        marginBottom: 10
    }

});