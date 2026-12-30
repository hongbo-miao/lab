pub mod flight_log {
    pub mod types {
        pub mod current_flight_log;
        pub mod flight_log;
        pub mod flight_log_summary;
        pub mod series;
    }
    pub mod utils {
        #[cfg(test)]
        pub mod create_test_log;
        pub mod downsample;
        pub mod get_value;
        pub mod read_flight_log;
    }
}
