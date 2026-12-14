"""Names that vulture reports for this package alone, but that are used by dsp-tools or by Protocol implementations."""

from typing import Any

_: Any = None

# Protocol attributes: declared in a Protocol, set by the live client or read by dsp-tools.
_.children
_.details
_.error_code
_.error_message
_.id
_.internal_filename
_.listinfo
_.status

# Live client classes: instantiated by dsp-tools only.
_.AuthenticationClientLive
_.DataImportClientLive
_.ListCreateClientLive
_.ListGetClientLive
_.MigrationExportClientLive
_.MigrationImportClientLive
_.OntologyCreateClientLive
_.ProjectClientLive
_.ResourceClientLive
_.ValueClientLive

# Client methods: declared in a Protocol, implemented by a live client, called by dsp-tools only.
_.add_list_node
_.add_user_as_project_admin
_.add_user_as_project_member
_.add_user_to_custom_groups
_.create_new_doap
_.create_new_group
_.create_new_list
_.delete_class_mapping
_.delete_doap
_.delete_export
_.delete_import
_.delete_property_mapping
_.get_all_groups
_.get_all_list_iris_and_names
_.get_all_lists_and_nodes
_.get_all_users
_.get_default_data_authorship
_.get_download
_.get_knora_api
_.get_last_modification_date
_.get_licenses_of_a_project
_.get_ontologies
_.get_project_doaps
_.get_project_iri
_.get_project_shortname
_.get_resource
_.get_resource_metadata
_.get_status
_.ingest
_.post_copyright_holders
_.post_export
_.post_import
_.post_new_class
_.post_new_ontology
_.post_new_project
_.post_new_property
_.post_new_user
_.post_new_value
_.post_resource
_.post_resource_cardinalities
_.put_class_mapping
_.put_property_mapping
_.replace_existing_value
_.retrieve_failed_files_csv
_.retrieve_mapping_generator
_.set_resource_side_legal_info
_.trigger_ingest_process
_.upload_file

# Test code: the attributes of a Mock, and the arguments that @patch injects.
_.return_value
_.side_effect
_.log_req
_.log_resp

# Test code: the attributes of a real requests.Response that a test builds by hand.
_.raw

# Temporary: the operations of the create interface are stubs.
# Remove this section when the operations and their tests exist.
# Operations and their parameters
_.add_controlled_vocabulary
_.add_data_model
_.add_group
_.add_membership
_.add_user
_.allowed_operations
_.connect
_.create_project
_.set_legal_settings
_.set_permission_settings
_.dry_run
_.on_progress
# Fields of the results
_.created
_.skipped
# ProgressStep members
_.PROJECT
_.CARDINALITIES
_.PERMISSIONS
_.CONTROLLED_VOCABULARIES
_.GROUPS
_.USERS
_.MEMBERSHIPS
_.DATA_MODELS
_.PROPERTIES
# Operation members
_.CREATE_PROJECT
_.SET_LEGAL_SETTINGS
_.SET_PERMISSION_SETTINGS
_.ADD_USER
_.ADD_GROUP
_.ADD_MEMBERSHIP
_.ADD_DATA_MODEL
_.ADD_CONTROLLED_VOCABULARY
# License members: the internal mapping to the server values will use them
_.CC_BY_SA_4_0
_.CC_BY_NC_4_0
_.CC_BY_NC_SA_4_0
_.CC_BY_ND_4_0
_.CC_BY_NC_ND_4_0
_.CC_PDM_1_0
_.AI_GENERATED
_.UNKNOWN
_.PUBLIC_DOMAIN
_.BORIS
_.OPEN_LICENCE_2_0
_.NOC_NC_1_0

# Internal create code: the entry points and the server values that the operations modules (`*/operations.py`) use.
_.make_dsp_ontology_prefix
_.create_lists
_.create_new_ontologies
_.add_all_cardinalities
_.limited_selection
_.BOOLEAN
_.COLOR
_.DATE
_.DECIMAL
_.GEOLOCATION
_.GEONAME
_.INT
_.TIME
_.URI
_.CHECKBOX
_.COLORPICKER
_.SPINBOX
_.GEONAMES
_.RICHTEXT
_.SEARCHBOX
_.TIME_STAMP
